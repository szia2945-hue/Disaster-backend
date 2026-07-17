// ============================================================
// notifications.js
// YEH FILE static/js/ FOLDER MEIN RAKHO
// Har page mein include karo:
// <script src="/static/js/notifications.js"></script>
// ============================================================

const DisasterNotify = (() => {

    // ---- REGISTER SERVICE WORKER ----
    async function registerSW() {
        if (!('serviceWorker' in navigator)) {
            console.warn('Service Worker not supported');
            return null;
        }
        try {
            const reg = await navigator.serviceWorker.register('/sw.js', { scope: '/' });
            console.log('✅ Service Worker registered:', reg.scope);
            return reg;
        } catch (e) {
            console.error('SW registration failed:', e);
            return null;
        }
    }

    // ---- REQUEST PERMISSION ----
    async function requestPermission() {
        if (!('Notification' in window)) return 'unsupported';

        if (Notification.permission === 'granted') return 'granted';
        if (Notification.permission === 'denied')  return 'denied';

        const result = await Notification.requestPermission();
        return result;
    }

    // ---- SHOW LOCAL NOTIFICATION (no server needed) ----
    function showLocal(title, body, options = {}) {
        if (Notification.permission !== 'granted') return;

        const sw = navigator.serviceWorker.controller;
        if (sw) {
            // Via service worker (better — works in background)
            navigator.serviceWorker.ready.then(reg => {
                reg.showNotification(title, {
                    body,
                    icon:    '/static/icon.png',
                    vibrate: [200, 100, 200],
                    tag:     options.tag || 'disaster-alert',
                    requireInteraction: options.critical || false,
                    data:    { url: options.url || '/dashboard' },
                    actions: [
                        { action: 'view',    title: '👁️ View' },
                        { action: 'dismiss', title: '❌ Dismiss' }
                    ],
                    ...options
                });
            });
        } else {
            // Fallback: direct notification
            new Notification(title, { body, icon: '/static/icon.png', ...options });
        }
    }

    // ---- DISASTER ALERT NOTIFICATION ----
    function disasterAlert(disaster, severity, affectedArea) {
        const SEVERITY_EMOJI = {
            'National Disaster': '🔴',
            'Emergency':         '🟠',
            'Risk':              '🟡',
            'Warning':           '🟢'
        };
        const DISASTER_EMOJI = {
            fire: '🔥', flood: '🌊', earthquake: '🏚️', cyclone: '🌀'
        };

        const sevEmoji = SEVERITY_EMOJI[severity] || '🚨';
        const disEmoji = DISASTER_EMOJI[disaster]  || '⚠️';

        showLocal(
            `${sevEmoji} ${severity.toUpperCase()} ALERT`,
            `${disEmoji} ${disaster.toUpperCase()} detected in ${affectedArea || 'Pakistan'}. Immediate action required!`,
            {
                tag:      'disaster-' + disaster,
                critical: severity === 'National Disaster' || severity === 'Emergency',
                url:      '/dashboard'
            }
        );
    }

    // ---- SOS NOTIFICATION ----
    function sosAlert(lat, lng) {
        showLocal(
            '🚨 SOS ALERT SENT',
            `Your emergency location (${lat?.toFixed(4)}, ${lng?.toFixed(4)}) has been sent to rescue services.`,
            { tag: 'sos-alert', critical: true, url: '/emergency' }
        );
    }

    // ---- SENSOR WARNING ----
    function sensorWarning(type, value) {
        const msgs = {
            flood_risk:     `💧 Water level critical: ${value}m — Flood risk HIGH`,
            earthquake_risk:`🌍 Seismic activity: ${value} — Earthquake risk`,
            fire_risk:      `🔥 Temperature: ${value}°C — Fire risk detected`
        };
        showLocal('⚠️ Sensor Warning', msgs[type] || `Sensor alert: ${type}`, {
            tag: 'sensor-' + type,
            url: '/sensors'
        });
    }

    // ---- POLL FOR NEW ALERTS (every 30s) ----
    let lastAlertId   = null;
    let pollInterval  = null;

    async function startPolling() {
        if (pollInterval) return;
        pollInterval = setInterval(async () => {
            try {
                const resp   = await fetch('/dashboard-data');
                const alerts = await resp.json();
                if (alerts.length > 0) {
                    const latest = alerts[0];
                    const alertId = latest._id || latest.timestamp;
                    if (alertId && alertId !== lastAlertId) {
                        lastAlertId = alertId;
                        // Only notify if it's a real disaster
                        if (latest.severity !== 'Warning') {
                            disasterAlert(latest.disaster, latest.severity, latest.affected_area);
                        }
                    }
                }
            } catch (e) {}
        }, 30000);
        console.log('✅ Alert polling started (30s interval)');
    }

    function stopPolling() {
        if (pollInterval) { clearInterval(pollInterval); pollInterval = null; }
    }

    // ---- INIT (call this on every page) ----
    async function init() {
        await registerSW();
        const perm = await requestPermission();
        if (perm === 'granted') {
            startPolling();
            console.log('✅ Push notifications active');
        }
        return perm;
    }

    // Public API
    return { init, disasterAlert, sosAlert, sensorWarning, showLocal, requestPermission };

})();

// Auto-init when script loads
document.addEventListener('DOMContentLoaded', () => DisasterNotify.init());