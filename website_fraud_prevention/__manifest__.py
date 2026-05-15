{
    "name": "Fraud Prevention",
    "version": "19.0.1.0.0",
    "category": "Website/Website",
    "summary": "Prevent fake COD orders by limiting order frequency and quantity",
    "description": """
Fraud Prevention for Odoo eCommerce
====================================
This module prevents fake Cash on Delivery (COD) orders on the eCommerce storefront by:
- Limiting order frequency per device and IP
- Enforcing a per-item quantity cap
- Providing IP whitelist functionality
- Tracking successful checkouts
    """,
    "author": "Krawn",
    "depends": [
        "website_sale",
        "website",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/fraud_whitelist_ip_views.xml",
        "views/fraud_order_log_views.xml",
        "views/res_config_settings_views.xml",
        "views/menu_views.xml",
        "views/templates/fraud_templates.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "website_fraud_prevention/static/src/js/fraud_prevention.js",
        ],
    },
    "installable": True,
    "application": True,
    "license": "LGPL-3",
}
