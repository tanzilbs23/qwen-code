# -*- coding: utf-8 -*-
from odoo import models, fields


class FraudOrderLog(models.Model):
    _name = 'fraud.order.log'
    _description = 'Fraud Order Log'
    _order = 'create_date DESC'

    order_id = fields.Many2one('sale.order', string='Order', required=True)
    ip_address = fields.Char(string='IP Address', required=True)
    device_cookie_id = fields.Char(string='Device Cookie ID')
    create_date = fields.Datetime(string='Created On')
