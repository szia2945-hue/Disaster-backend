// ============================================================
// SERVICE WORKER — Disaster AI
// static/ folder mein rakho
// ============================================================

const CACHE_NAME  = 'disaster-ai-v3';
const OFFLINE_URL = '/offline';

// Yeh sab pages offline mein kaam karengi
const CACHE_URLS = [
    '/',
    '/detect',
    '/dashboard',
    '/emergency',
    '/nearby',
    '/sensors',
    '/storm',
    '/fristaid',
    '/offline',
];

// External assets
const CACHE_EXTERNAL = [
    'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css',
    'https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap',
    'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css',
    'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js',
];

// ============================================================
// INSTALL — cache everything
// ============================================================
self.addEventListener('install', event => {
    console.log('[SW] Installing v3...');
    event.waitUntil(
        caches.open(CACHE_NAME).then(async cache => {
            // Cache local pages
            for (const url of CACHE_URLS) {
                try {
                    await cache.add(url);
                    console.log('[SW] Cached:', url);
                } catch(e) {
                    console.warn('[SW] Failed to cache:', url, e.message);
                }
            }
            // Cache external assets
            for (const url of CACHE_EXTERNAL) {
                try {
                    await cache.add(url);
                } catch(e) {
                    console.warn('[SW] External cache failed:', url);
                }
            }
        }).then(() => {
            console.log('[SW] All pages cached for offline use ✅');
            return self.skipWaiting();
        })
    );
});

// ============================================================
// ACTIVATE — delete old caches
// ============================================================
self.addEventListener('activate', event => {
    console.log('[SW] Activating...');
    event.waitUntil(
        caches.keys().then(keys =>
            Promise.all(
                keys.filter(k => k !== CACHE_NAME)
                    .map(k => {
                        console.log('[SW] Deleting old cache:', k);
                        return caches.delete(k);
                    })
            )
        ).then(() => self.clients.claim())
    );
});

// ============================================================
// FETCH — Network first, then cache, then offline page
// ============================================================
self.addEventListener('fetch', event => {
    // Only handle GET
    if (event.request.method !== 'GET') return;

    const url = new URL(event.request.url);

    // API calls — always network, never cache
    const API_ROUTES = [
        '/predict', '/sos', '/dashboard-data',
        '/sensor-status', '/storm-check',
        '/satellite-data', '/location-update',
        '/push-notify', '/firebase'
    ];
    if (API_ROUTES.some(r => url.pathname.startsWith(r))) {
        event.respondWith(
            fetch(event.request).catch(() =>
                new Response(JSON.stringify({ error: 'offline', message: 'No internet connection' }),
                    { headers: { 'Content-Type': 'application/json' } })
            )
        );
        return;
    }

    // Pages + assets — Network first, fallback to cache
    event.respondWith(
        fetch(event.request)
            .then(response => {
                // Save fresh copy to cache
                if (response && response.status === 200) {
                    const clone = response.clone();
                    caches.open(CACHE_NAME).then(cache => cache.put(event.request, clone));
                }
                return response;
            })
            .catch(async () => {
                // Network failed — try cache
                const cached = await caches.match(event.request);
                if (cached) {
                    console.log('[SW] Serving from cache:', event.request.url);
                    return cached;
                }

                // If HTML page — show offline page
                if (event.request.headers.get('accept')?.includes('text/html')) {
                    const offlinePage = await caches.match(OFFLINE_URL);
                    if (offlinePage) return offlinePage;
                }

                // Last resort
                return new Response('<h1>You are offline</h1><p>Please check your internet connection.</p>',
                    { headers: { 'Content-Type': 'text/html' } });
            })
    );
});

// ============================================================
// PUSH NOTIFICATIONS
// ============================================================
self.addEventListener('push', event => {
    let data = {
        title: '🚨 Disaster Alert',
        body:  'New disaster detected in Pakistan!',
        url:   '/dashboard'
    };
    try {
        if (event.data) data = { ...data, ...event.data.json() };
    } catch(e) {}

    event.waitUntil(
        self.registration.showNotification(data.title, {
            body:    data.body,
            icon:    '/static/icon-192.png',
            badge:   '/static/icon-192.png',
            vibrate: [300, 100, 300, 100, 300],
            tag:     'disaster-alert',
            renotify: true,
            data:    { url: data.url },
            actions: [
                { action: 'view',    title: '👁️ View' },
                { action: 'dismiss', title: '❌ Dismiss' }
            ]
        })
    );
});

self.addEventListener('notificationclick', event => {
    event.notification.close();
    if (event.action === 'dismiss') return;
    const url = event.notification.data?.url || '/dashboard';
    event.waitUntil(clients.openWindow(url));
});

console.log('[SW] Disaster AI SW v3 loaded ✅');