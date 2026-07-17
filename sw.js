// ============================================================
// SERVICE WORKER — sw.js
// YEH FILE PROJECT ROOT MEIN RAKHO (app.py ke sath)
// static/ folder mein NAHI — root mein
// ============================================================

const CACHE_NAME = 'disaster-response-v1';
const ASSETS = [
    '/',
    '/detect',
    '/dashboard',
    '/emergency',
    '/nearby',
    '/offline'
];

// ---- INSTALL ----
self.addEventListener('install', event => {
    event.waitUntil(
        caches.open(CACHE_NAME).then(cache => cache.addAll(ASSETS))
    );
    self.skipWaiting();
});

// ---- ACTIVATE ----
self.addEventListener('activate', event => {
    event.waitUntil(
        caches.keys().then(keys =>
            Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k)))
        )
    );
    self.clients.claim();
});

// ---- FETCH (offline support) ----
self.addEventListener('fetch', event => {
    event.respondWith(
        fetch(event.request).catch(() =>
            caches.match(event.request).then(r => r || caches.match('/offline'))
        )
    );
});

// ---- PUSH NOTIFICATION RECEIVED ----
self.addEventListener('push', event => {
    let data = { title: '🚨 Disaster Alert', body: 'New disaster detected!', type: 'unknown' };
    try { data = event.data.json(); } catch (e) {}

    const options = {
        body:    data.body,
        icon:    '/static/icon.png',
        badge:   '/static/badge.png',
        vibrate: [300, 100, 300, 100, 300],
        tag:     'disaster-alert',
        renotify: true,
        requireInteraction: data.type === 'Critical',
        data: { url: data.url || '/dashboard' },
        actions: [
            { action: 'view',    title: '👁️ View Dashboard' },
            { action: 'dismiss', title: '❌ Dismiss'        }
        ]
    };

    event.waitUntil(
        self.registration.showNotification(data.title, options)
    );
});

// ---- NOTIFICATION CLICK ----
self.addEventListener('notificationclick', event => {
    event.notification.close();
    if (event.action === 'dismiss') return;

    const url = event.notification.data?.url || '/dashboard';
    event.waitUntil(
        clients.matchAll({ type: 'window', includeUncontrolled: true }).then(clientList => {
            for (const client of clientList) {
                if (client.url.includes(url) && 'focus' in client) {
                    return client.focus();
                }
            }
            if (clients.openWindow) return clients.openWindow(url);
        })
    );
});

// ---- BACKGROUND SYNC (disaster alerts) ----
self.addEventListener('sync', event => {
    if (event.tag === 'disaster-sync') {
        event.waitUntil(syncDisasterAlerts());
    }
});

async function syncDisasterAlerts() {
    try {
        const resp = await fetch('/dashboard-data');
        const alerts = await resp.json();
        if (alerts.length > 0) {
            const latest = alerts[0];
            self.registration.showNotification('🚨 Disaster Alert Update', {
                body: `${latest.disaster} detected — ${latest.severity}`,
                icon: '/static/icon.png',
                tag:  'disaster-sync'
            });
        }
    } catch (e) {}
}