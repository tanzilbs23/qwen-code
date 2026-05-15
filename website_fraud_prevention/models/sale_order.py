# -*- coding: utf-8 -*-
from odoo import models, api, _
from odoo.exceptions import ValidationError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _action_confirm(self):
        """
        Override _action_confirm to log successful eCommerce orders.
        This only applies to website orders, not backend orders.
        """
        result = super(SaleOrder, self)._action_confirm()
        
        # Only log for website orders (eCommerce)
        for order in self:
            if order.website_id:  # This is an eCommerce order
                # Get IP and device ID from request context if available
                ip_address = self.env.context.get('fraud_ip_address', '')
                device_cookie_id = self.env.context.get('fraud_device_cookie_id', '')
                
                # Create log entry
                self.env['fraud.order.log'].sudo().create({
                    'order_id': order.id,
                    'ip_address': ip_address,
                    'device_cookie_id': device_cookie_id,
                })
        
        return result


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    @api.model
    def create(self, vals):
        """
        Override create to enforce max quantity per line for website orders.
        """
        # Check if this is a website order
        order_id = vals.get('order_id')
        if order_id:
            order = self.env['sale.order'].browse(order_id)
            if order.website_id:
                # Get max qty setting
                max_qty = int(self.env['ir.config_parameter'].sudo().get_param(
                    'website_fraud_prevention.fraud_max_qty_per_line', default=3))
                
                # Cap quantity if exceeds max
                product_uom_qty = vals.get('product_uom_qty', 0)
                if product_uom_qty > max_qty:
                    vals['product_uom_qty'] = max_qty
        
        return super(SaleOrderLine, self).create(vals)

    def write(self, vals):
        """
        Override write to enforce max quantity per line for website orders.
        """
        for line in self:
            if line.order_id.website_id:
                # Get max qty setting
                max_qty = int(self.env['ir.config_parameter'].sudo().get_param(
                    'website_fraud_prevention.fraud_max_qty_per_line', default=3))
                
                # Cap quantity if exceeds max
                if 'product_uom_qty' in vals and vals['product_uom_qty'] > max_qty:
                    vals['product_uom_qty'] = max_qty
        
        return super(SaleOrderLine, self).write(vals)
