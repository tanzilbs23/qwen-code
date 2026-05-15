# -*- coding: utf-8 -*-
from odoo import models, fields


class FraudWhitelistIp(models.Model):
    _name = 'fraud.whitelist.ip'
    _description = 'Fraud Whitelist IP Addresses'

    name = fields.Char(string='IP Address', required=True)
    description = fields.Char(string='Description')
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('unique_ip', 'UNIQUE(name)', 'This IP address is already whitelisted!'),
    ]
