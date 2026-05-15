# -*- coding: utf-8 -*-
import logging
from datetime import timedelta

from odoo import http, _
from odoo.http import request
from odoo.exceptions import ValidationError
from odoo.addons.website_sale.controllers.main import WebsiteSale

_logger = logging.getLogger(__name__)


class WebsiteSaleFraudPrevention(WebsiteSale):
    """Override WebsiteSale controller to add fraud prevention checks."""

    def _get_client_ip(self):
        """Get client IP address, handling X-Forwarded-For headers for proxy/CDN environments."""
        if request.httprequest.environ.get('HTTP_X_FORWARDED_FOR'):
            # X-Forwarded-For can contain multiple IPs, take the first one (client IP)
            ip = request.httprequest.environ.get('HTTP_X_FORWARDED_FOR').split(',')[0].strip()
        elif request.httprequest.environ.get('HTTP_X_REAL_IP'):
            ip = request.httprequest.environ.get('HTTP_X_REAL_IP')
        else:
            ip = request.httprequest.environ.get('REMOTE_ADDR', '')
        return ip

    def _get_device_cookie_id(self):
        """Get device cookie ID from request cookies."""
        return request.httprequest.cookies.get('krawn_device_id', None)

    def _is_ip_whitelisted(self, ip_address):
        """Check if IP is in whitelist."""
        whitelist = request.env['fraud.whitelist.ip'].sudo().search([
            ('name', '=', ip_address),
            ('active', '=', True)
        ], limit=1)
        return bool(whitelist)

    def _check_order_frequency(self, ip_address, device_cookie_id):
        """
        Check if order frequency limit has been reached.
        Returns (is_blocked, hours, minutes) tuple.
        """
        if not ip_address and not device_cookie_id:
            return False, 0, 0

        # Get configuration
        max_orders = int(request.env['ir.config_parameter'].sudo().get_param(
            'website_fraud_prevention.fraud_max_orders_per_device', default=2))
        lock_hours = float(request.env['ir.config_parameter'].sudo().get_param(
            'website_fraud_prevention.fraud_lock_duration_hours', default=6.0))

        # Calculate time threshold
        threshold = http.datetime.now() - timedelta(hours=lock_hours)

        # Build domain for checking recent orders
        domain = [('create_date', '>=', threshold)]
        
        if ip_address and device_cookie_id:
            domain.append('|')
            domain.append(('ip_address', '=', ip_address))
            domain.append(('device_cookie_id', '=', device_cookie_id))
        elif ip_address:
            domain.append(('ip_address', '=', ip_address))
        elif device_cookie_id:
            domain.append(('device_cookie_id', '=', device_cookie_id))

        # Count recent orders
        log_count = request.env['fraud.order.log'].sudo().search_count(domain)

        if log_count >= max_orders:
            # Calculate remaining wait time
            oldest_in_window = request.env['fraud.order.log'].sudo().search(
                domain, order='create_date ASC', limit=1)
            if oldest_in_window:
                time_remaining = oldest_in_window.create_date + timedelta(hours=lock_hours) - http.datetime.now()
                if time_remaining.total_seconds() > 0:
                    hours = int(time_remaining.total_seconds() // 3600)
                    minutes = int((time_remaining.total_seconds() % 3600) // 60)
                    return True, hours, minutes
            return True, int(lock_hours), 0

        return False, 0, 0

    @http.route(['/shop/cart/update'], type='json', auth='public', website=True)
    def cart_update(self, product_id, add_qty=1, set_qty=0, **kw):
        """
        Override cart_update to enforce quantity restrictions per line item.
        """
        # Get max quantity setting
        max_qty = int(request.env['ir.config_parameter'].sudo().get_param(
            'website_fraud_prevention.fraud_max_qty_per_line', default=3))

        # Parse quantities
        try:
            add_qty = int(add_qty) if add_qty else 0
            set_qty = int(set_qty) if set_qty else 0
        except (ValueError, TypeError):
            add_qty = 1
            set_qty = 0

        # If using set_qty, check against max
        if set_qty > 0 and set_qty > max_qty:
            set_qty = max_qty
        
        # If using add_qty, we need to check the resulting quantity
        # This is a simplified check - the actual cart logic will handle the final quantity
        if set_qty == 0 and add_qty > max_qty:
            add_qty = max_qty

        # Call parent method with potentially modified quantities
        result = super(WebsiteSaleFraudPrevention, self).cart_update(
            product_id, add_qty=add_qty, set_qty=set_qty, **kw)

        # Check if quantity was capped and return warning in response
        order = request.website.sale_get_order()
        if order:
            for line in order.order_line:
                if line.product_id.id == int(product_id) and line.product_uom_qty > max_qty:
                    # This shouldn't happen due to our capping above, but just in case
                    line.product_uom_qty = max_qty
                    result['warning'] = _('Maximum quantity per item is restricted to %d.') % max_qty

        return result

    @http.route(['/shop/payment'], type='http', auth='public', website=True, sitemap=False)
    def payment(self, **post):
        """
        Override payment route to check order frequency before showing payment page.
        """
        # Only check for eCommerce orders (not backend orders)
        order = request.website.sale_get_order()
        if not order or not order.website_id:
            return super(WebsiteSaleFraudPrevention, self).payment(**post)

        # Get client IP and device ID
        ip_address = self._get_client_ip()
        device_cookie_id = self._get_device_cookie_id()

        # Skip check if IP is whitelisted
        if self._is_ip_whitelisted(ip_address):
            # Pass IP and device ID to context for logging
            return super(WebsiteSaleFraudPrevention, self.with_context(
                fraud_ip_address=ip_address,
                fraud_device_cookie_id=device_cookie_id
            )).payment(**post)

        # Check order frequency
        is_blocked, hours, minutes = self._check_order_frequency(ip_address, device_cookie_id)
        
        if is_blocked:
            # Redirect to cart with error message
            error_message = _(
                "Order limit reached. To prevent fraud, please wait %d hours and %d minutes "
                "before ordering again, or contact the Krawn FB page."
            ) % (hours, minutes)
            request.session['fraud_error'] = error_message
            return request.redirect('/shop/cart')

        # Pass IP and device ID to context for logging
        return super(WebsiteSaleFraudPrevention, self.with_context(
            fraud_ip_address=ip_address,
            fraud_device_cookie_id=device_cookie_id
        )).payment(**post)

    @http.route(['/shop/confirm_order'], type='http', auth='public', website=True, csrf=False)
    def confirm_order(self, **post):
        """
        Override confirm_order to perform final fraud check before order confirmation.
        This intercepts the "Pay Now" / "Confirm Order" process.
        """
        # Only check for eCommerce orders (not backend orders)
        order = request.website.sale_get_order()
        if not order or not order.website_id:
            return super(WebsiteSaleFraudPrevention, self).confirm_order(**post)

        # Get client IP and device ID
        ip_address = self._get_client_ip()
        device_cookie_id = self._get_device_cookie_id()

        # Skip check if IP is whitelisted
        if self._is_ip_whitelisted(ip_address):
            # Pass IP and device ID to context for logging
            return super(WebsiteSaleFraudPrevention, self.with_context(
                fraud_ip_address=ip_address,
                fraud_device_cookie_id=device_cookie_id
            )).confirm_order(**post)

        # Check order frequency
        is_blocked, hours, minutes = self._check_order_frequency(ip_address, device_cookie_id)
        
        if is_blocked:
            error_message = _(
                "Order limit reached. To prevent fraud, please wait %d hours and %d minutes "
                "before ordering again, or contact the Krawn FB page."
            ) % (hours, minutes)
            raise ValidationError(error_message)

        # Pass IP and device ID to context for logging
        return super(WebsiteSaleFraudPrevention, self.with_context(
            fraud_ip_address=ip_address,
            fraud_device_cookie_id=device_cookie_id
        )).confirm_order(**post)

    @http.route(['/shop/process_payment'], type='json', auth='public', website=True)
    def shop_process_payment(self, **post):
        """
        Override shop_process_payment to add fraud check before processing.
        """
        # Only check for eCommerce orders
        order = request.website.sale_get_order()
        if not order or not order.website_id:
            return super(WebsiteSaleFraudPrevention, self).shop_process_payment(**post)

        # Get client IP and device ID
        ip_address = self._get_client_ip()
        device_cookie_id = self._get_device_cookie_id()

        # Skip check if IP is whitelisted
        if self._is_ip_whitelisted(ip_address):
            # Pass IP and device ID to context for logging
            return super(WebsiteSaleFraudPrevention, self.with_context(
                fraud_ip_address=ip_address,
                fraud_device_cookie_id=device_cookie_id
            )).shop_process_payment(**post)

        # Check order frequency
        is_blocked, hours, minutes = self._check_order_frequency(ip_address, device_cookie_id)
        
        if is_blocked:
            error_message = _(
                "Order limit reached. To prevent fraud, please wait %d hours and %d minutes "
                "before ordering again, or contact the Krawn FB page."
            ) % (hours, minutes)
            return {'error': error_message}

        # Pass IP and device ID to context for logging
        return super(WebsiteSaleFraudPrevention, self.with_context(
            fraud_ip_address=ip_address,
            fraud_device_cookie_id=device_cookie_id
        )).shop_process_payment(**post)


class WebsiteSaleCartJsonFraud(http.Controller):
    """Additional controller for JSON cart operations with fraud prevention."""

    @http.route(['/website_fraud_prevention/get_max_qty'], type='json', auth='public', website=True)
    def get_max_qty_per_line(self):
        """Return the maximum quantity per line setting."""
        max_qty = int(request.env['ir.config_parameter'].sudo().get_param(
            'website_fraud_prevention.fraud_max_qty_per_line', default=3))
        return {'max_qty': max_qty}
