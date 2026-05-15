// Fraud Prevention - Device Cookie Management
odoo.define('website_fraud_prevention.fraud_prevention', function (require) {
    'use strict';

    const publicWidget = require('web.public.widget');

    // Helper function to generate UUID v4
    function generateUUID() {
        return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
            var r = Math.random() * 16 | 0;
            var v = c === 'x' ? r : (r & 0x3 | 0x8);
            return v.toString(16);
        });
    }

    // Helper function to set cookie
    function setCookie(name, value, days) {
        var expires = "";
        if (days) {
            var date = new Date();
            date.setTime(date.getTime() + (days * 24 * 60 * 60 * 1000));
            expires = "; expires=" + date.toUTCString();
        }
        document.cookie = name + "=" + (value || "") + expires + "; path=/; SameSite=Lax";
    }

    // Helper function to get cookie
    function getCookie(name) {
        var nameEQ = name + "=";
        var ca = document.cookie.split(';');
        for (var i = 0; i < ca.length; i++) {
            var c = ca[i];
            while (c.charAt(0) === ' ') c = c.substring(1, c.length);
            if (c.indexOf(nameEQ) === 0) {
                return c.substring(nameEQ.length, c.length);
            }
        }
        return null;
    }

    // Initialize or retrieve device cookie on page load
    publicWidget.registry.FraudPreventionDeviceTracker = publicWidget.Widget.extend({
        selector: '.o_website_sale',
        
        start: function () {
            var self = this;
            
            // Check if krawn_device_id cookie exists
            var deviceId = getCookie('krawn_device_id');
            
            if (!deviceId) {
                // Generate new UUID and set cookie for 1 year
                deviceId = generateUUID();
                setCookie('krawn_device_id', deviceId, 365);
                console.log('Fraud Prevention: New device ID generated:', deviceId);
            } else {
                console.log('Fraud Prevention: Existing device ID found:', deviceId);
            }
            
            // Store device ID in a data attribute for form submission
            this.$el.attr('data-device-id', deviceId);
            
            return this._super.apply(this, arguments);
        },
    });

    // Export helper functions for use in other modules
    return {
        getCookie: getCookie,
        setCookie: setCookie,
        generateUUID: generateUUID,
    };
});
