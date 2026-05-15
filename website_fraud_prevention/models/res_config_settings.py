# -*- coding: utf-8 -*-
from odoo import models, fields


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    fraud_max_qty_per_line = fields.Integer(
        string='Max Quantity Per Line Item',
        default=3,
        config_parameter='website_fraud_prevention.fraud_max_qty_per_line'
    )
    fraud_max_orders_per_device = fields.Integer(
        string='Max Orders Per Device/IP',
        default=2,
        config_parameter='website_fraud_prevention.fraud_max_orders_per_device'
    )
    fraud_lock_duration_hours = fields.Float(
        string='Lock Duration (Hours)',
        default=6.0,
        config_parameter='website_fraud_prevention.fraud_lock_duration_hours'
    )
