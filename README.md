# Disaster Response System (Backend)

An AI-powered disaster detection and emergency response web application built with **Flask**. Users upload an image, the AI model classifies whether it shows a natural disaster, and, after a **human confirms** the detection, SMS and email alerts are sent to the relevant authorities. The project also includes live sensor and weather monitoring, satellite data, an SOS feature, and a role-based admin panel.

---

## Features

### AI Detection
- Image-based disaster classification using trained Keras / TFLite models (`cascade_predict` in `ai_analysis.py`)
- Two-stage models: a binary model (disaster / no disaster) and a multi-class natural disaster model
- Severity levels: Critical, High, Medium, Low (mapped to National Disaster, Emergency, Risk, Warning)
- Every prediction is saved to a prediction history

### Confirm-Before-Send Alerts
- Detections with confidence of 70% or more are placed in a pending queue
- A human must **Confirm** or **Reject** the alert
- Only a confirmed alert sends SMS and email to the admin and to all active authorities
- Duplicate alerts for the same disaster and city within 10 minutes are skipped
- Confirmed alerts are stored in MongoDB

### Emergency Tools
- SOS button that sends the user's location by SMS and email
- IP-based real location detection
- Location tracking and history
- Nearby help, first aid guide, and offline page
- Sensor monitoring and storm / weather risk check (OpenWeather API)
- Satellite disaster data (fires, earthquakes, floods, cyclones)
- QR code so the app can be opened quickly on a phone
- PWA support (service worker and manifest)

### Authentication and Security
- Signup, login, logout, and forgot password (new password is sent by email)
- The first account created automatically becomes **Admin**
- Roles: `Admin`, `NDMA`, `Rescue 1122`, `Public User`
- Password hashing, CSRF protection, rate limiting, secure session cookies, and security headers
- Audit log of important actions

### Admin Panel (`/admin`)
- User management (change roles, activate / deactivate accounts), Admin only
- Rescue team management
- Authorities management (who receives alerts)
- Notification center
- Disaster history and analytics
- AI prediction history
- Weather and satellite monitoring
- Image gallery
- Audit logs, Admin only
- PDF and Excel report export

---

## Tech Stack

| Area | Technology |
|------|------------|
| Backend | Python, Flask |
| AI / ML | TensorFlow / Keras, TFLite, scikit-learn |
| Databases | SQLite (users, teams, logs) via Flask-SQLAlchemy, MongoDB (alerts, locations) |
| Cloud | Firebase Realtime Database |
| Security | Flask-Limiter, Werkzeug password hashing, CSRF tokens |
| Reports | ReportLab (PDF), OpenPyXL (Excel) |
| Other | Requests, geocoder, qrcode, python-dotenv |

---

## Project Structure

```
Disaster-backend/
├── app.py                    # Main Flask application (routes, auth, admin, alerts)
├── admin.py                  # Admin logic
├── ai_analysis.py            # AI prediction (cascade_predict)
├── alert_module.py           # SMS and email sending
├── sensor_data.py            # Sensor readings and storm analysis
├── satellite.py              # Satellite disaster data
├── qr_generator.py           # QR code and local IP helper
├── disaster_binary.keras     # Binary model (disaster / no disaster)
├── natural_disaster.keras    # Multi-class natural disaster model
├── model.tflite              # TFLite model
├── disaster_app/assets/      # Model for the mobile app
├── static/                   # Static files (QR image, manifest.json)
├── templates/                # HTML pages
│   ├── index.html
│   ├── login.html
│   ├── dashboard.html
│   ├── detect.html
│   ├── emergency.html
│   └── admin/                # Admin panel pages
├── uploads/                  # Uploaded images (created automatically)
├── requirements.txt
├── pytest.ini
└── run_app.bat               # Quick start for Windows
```

---

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/szia2945-hue/Disaster-backend.git
   cd Disaster-backend
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   venv\Scripts\activate        # Windows
   source venv/bin/activate     # Linux / Mac
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Create a `.env` file** in the project root:
   ```env
   SECRET_KEY=your-long-random-secret-key
   MONGO_URI=your-mongodb-connection-string
   OPENWEATHER_API_KEY=your-openweather-api-key
   SESSION_COOKIE_SECURE=false
   ```
   Set `SESSION_COOKIE_SECURE=true` only when the app runs behind HTTPS.

5. **(Optional) Firebase**: place your `firebase-key.json` in the project root.

   Also add your email and SMS credentials as required by `alert_module.py`.

---

## Running the App

On Windows, double-click `run_app.bat`, or run:

```bash
python app.py
```

The server starts on port 5000:

- Local: `http://127.0.0.1:5000`
- Phone (same Wi-Fi): shown in the terminal, or scan the QR code at `/qr`

**First time:** open `/login` and sign up. The first account becomes the Admin.

---

## Main Routes

### Pages
| Route | Description |
|-------|-------------|
| `/` | Home page |
| `/detect` | Upload an image for AI detection |
| `/emergency` | Emergency page (SOS, location) |
| `/dashboard` | Dashboard (login required) |
| `/sensors`, `/storm`, `/satellite` | Monitoring pages |
| `/nearby`, `/fristaid`, `/offline` | Help pages |
| `/qr` | QR code for mobile access |
| `/admin` | Admin panel (Admin / NDMA / Rescue 1122) |

### API
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/signup` | Create an account |
| POST | `/api/login` | Log in |
| POST | `/api/logout` | Log out |
| POST | `/api/forgot-password` | Reset password by email |
| GET | `/api/me` | Current logged-in user |
| POST | `/predict` | Upload an image and get an AI prediction |
| GET | `/api/pending-alerts` | List alerts waiting for confirmation |
| POST | `/confirm-alert/<id>` | Confirm an alert and send SMS / email |
| POST | `/reject-alert/<id>` | Reject an alert (nothing is sent) |
| POST | `/sos` | Send an SOS alert |
| GET | `/get-location` | Get the current location |
| POST | `/location-update` | Save a location update |
| GET | `/get-location-history` | Recent location history |
| GET | `/dashboard-data` | Latest confirmed alerts |
| GET | `/sensor-status` | Sensor readings and analysis |
| GET | `/storm-check` | Storm risk from weather data |
| GET | `/satellite-data` | Satellite disaster data |
| POST | `/push-notify` | Save a push notification |
| GET | `/notification-history` | Recent notifications |
| GET | `/api/notifications/recent` | Recent notifications (logged-in users) |

---

## Running Tests

```bash
pytest
```

---

## Important Notes

- **Pending alerts are stored in memory.** If the server restarts, queued alerts are lost.
- Never upload `.env` or `firebase-key.json` to GitHub. Keep them in `.gitignore`.
- Rate limits are applied: for example, 20 predictions per hour and 8 login attempts per minute.

---

## License

Add your license here (e.g. MIT).
