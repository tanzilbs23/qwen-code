# Fraud Prevention Module for Odoo 19

## Overview
This module prevents fake Cash on Delivery (COD) orders on the eCommerce storefront by:
- Limiting order frequency per device and IP
- Enforcing a per-item quantity cap
- Providing IP whitelist functionality
- Tracking successful checkouts

## Features

### 1. Backend Configuration & UI
- **App Menu**: Top-level "Fraud Prevention" app icon
- **Settings**: Configurable parameters under Settings menu:
  - `fraud_max_qty_per_line` (Default: 3)
  - `fraud_max_orders_per_device` (Default: 2)
  - `fraud_lock_duration_hours` (Default: 6.0)
- **Whitelist**: Model `fraud.whitelist.ip` for exempt IP addresses
- **Logs**: Model `fraud.order.log` to track successful checkouts

### 2. Tracking Mechanism
- Long-lived cookie `krawn_device_id` (expires in 1 year)
- Automatic UUID generation if cookie doesn't exist
- Proper IP address capture with X-Forwarded-For header support

### 3. Rule A: Quantity Restriction
- Overrides `website_sale` cart update controller
- Automatically caps quantity at configured limit
- Frontend toast notification when limit is reached

### 4. Rule B: Order Frequency Block
- Intercepts "Confirm Order" / "Pay Now" process
- Checks against whitelist first
- Counts recent orders by IP or device cookie
- Dynamic error message with remaining wait time

### 5. Finalization
- Creates log entry on successful eCommerce order confirmation
- Rules NEVER apply to backend/manual orders

## Installation
1. Place this module in your Odoo addons directory
2. Update apps list: Settings → Apps → Update Apps List
3. Install "Fraud Prevention" module

## Usage
1. Configure settings under Fraud Prevention → Settings
2. Add trusted IPs to whitelist if needed
3. Monitor order logs under Fraud Prevention → Order Logs

## Technical Details
- **Technical Name**: `website_fraud_prevention`
- **Version**: 19.0.1.0.0
- **Dependencies**: website_sale, website
- **License**: LGPL-3
