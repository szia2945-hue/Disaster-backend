<div align="center">

# 🌍 AI-Based Disaster Detection & Emergency Response System

**An intelligent web platform that detects natural disasters from images, verifies them with a human in the loop, and instantly alerts the responsible authorities.**

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Backend-000000?logo=flask&logoColor=white)
![TensorFlow](https://img.shields.io/badge/TensorFlow-Keras%20%7C%20TFLite-FF6F00?logo=tensorflow&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-Database-47A248?logo=mongodb&logoColor=white)
![Firebase](https://img.shields.io/badge/Firebase-Realtime%20DB-FFCA28?logo=firebase&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-Users%20DB-003B57?logo=sqlite&logoColor=white)
![PWA](https://img.shields.io/badge/PWA-Ready-5A0FC8?logo=pwa&logoColor=white)
![Status](https://img.shields.io/badge/Status-Final%20Year%20Project-success)

</div>

---

## 📑 Table of Contents

1. [About the Project](#-about-the-project)
2. [Key Features](#-key-features)
3. [System Architecture](#-system-architecture)
4. [Tech Stack](#-tech-stack)
5. [Project Structure](#-project-structure)
6. [Getting Started](#-getting-started)
7. [User Roles](#-user-roles)
8. [API Reference](#-api-reference)
9. [Use Cases and Testing](#-use-cases-and-testing)
10. [Project Documentation](#-project-documentation)
11. [Security](#-security)
12. [Screenshots](#-screenshots)
13. [Future Improvements](#-future-improvements)
14. [Team](#-team)
15. [License](#-license)

---

## 📖 About the Project

Natural disasters such as floods, fires, earthquakes and storms cause heavy loss of life every year, and response is often delayed because information reaches the authorities too late.

This project is a **Final Year Project (FYP)** that tackles the problem with Artificial Intelligence. A user uploads an image, and a trained deep learning model decides whether it shows a disaster, which type it is, and how severe it is. Instead of blindly sending alerts, the system uses a **confirm-before-send** workflow: a human reviews the AI's detection first, and only then are SMS and email alerts sent to the authorities. This prevents false alarms while keeping response time short.

### Objectives

- Detect and classify natural disasters from images using AI
- Reduce false alarms through human confirmation
- Notify authorities (NDMA, Rescue 1122, Police, Hospitals, Army) by SMS and email
- Give citizens emergency tools such as SOS, nearby help and first aid
- Give administrators a complete management and analytics panel

---

## ✨ Key Features

### 🤖 AI Disaster Detection
- Two-stage model: a **binary model** (disaster / no disaster) followed by a **multi-class model** that identifies the disaster type
- Severity levels: **Critical, High, Medium, Low**
- Estimated affected radius, displaced population and help needed
- Every prediction is stored in the prediction history

### 🔔 Confirm-Before-Send Alerts
- Detections with **70% or higher confidence** go into a pending queue
- A human **confirms or rejects** each alert
- Only confirmed alerts trigger the **multi-channel alert system** (SMS, email and push notifications) to the admin and all active authorities
- Duplicate alerts for the same disaster and city within 10 minutes are skipped automatically

### 🆘 Emergency Tools
- One-tap **SOS** with GPS location by SMS and email
- Automatic IP-based location detection and location history
- **Nearby Help Finder** for hospitals and rescue services (Google Maps API)
- First aid guide and offline page
- QR code to open the app instantly on a phone
- Installable **PWA** with service worker

### 🛰️ Live Monitoring
- **Sensor data analysis with ML anomaly detection**
- Storm / weather risk analysis from live weather data (OpenWeather API)
- Satellite data for fires, earthquakes, floods and cyclones

### 🛡️ Admin Panel
- User and role management
- Rescue team management and status tracking
- Authorities management (who receives alerts)
- Notification broadcast center
- Disaster history and analytics charts
- AI prediction history and image gallery
- Audit logs
- **PDF and Excel report export**

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[User uploads image] --> B[Flask /predict]
    B --> C{AI Model<br/>cascade_predict}
    C -- Not a disaster --> D[Show: Normal / Safe]
    C -- Disaster, confidence below 70% --> E[Show low-confidence warning<br/>No alert sent]
    C -- Disaster, confidence 70% or more --> F[Queue pending alert]
    F --> G{Human review}
    G -- Reject --> H[Alert cancelled<br/>Nothing sent]
    G -- Confirm --> I[send_authority_alerts]
    I --> J[SMS and Email<br/>to authorities]
    I --> K[(MongoDB<br/>alert history)]
    B --> L[(SQLite<br/>prediction history)]
```

---

## 🧰 Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | Python, Flask |
| **AI / ML** | TensorFlow / Keras, TensorFlow Lite, scikit-learn |
| **Databases** | SQLite (users, teams, logs), MongoDB (alerts, locations), Firebase Realtime Database |
| **Frontend** | HTML, CSS, JavaScript (Jinja2 templates), PWA |
| **Security** | Flask-Limiter, Werkzeug password hashing, CSRF tokens |
| **Reports** | ReportLab (PDF), OpenPyXL (Excel) |
| **External APIs** | OpenWeather, Google Maps, IP geolocation (ipapi.co) |
| **Utilities** | Requests, geocoder, qrcode, python-dotenv |

---

## 📂 Project Structure

```
Disaster-backend/
│
├── app.py                    # Main Flask app: routes, auth, admin panel, alerts
├── admin.py                  # Admin logic
├── ai_analysis.py            # AI prediction (cascade_predict)
├── alert_module.py           # SMS and email sending
├── sensor_data.py            # Sensor readings and storm analysis
├── satellite.py              # Satellite disaster data
├── qr_generator.py           # QR code and local IP helper
│
├── disaster_binary.keras     # Model 1: disaster / no disaster
├── natural_disaster.keras    # Model 2: disaster type classification
├── model.tflite              # TFLite model (mobile)
├── disaster_app/assets/      # Model used by the mobile app
│
├── static/                   # Static files (QR image, manifest.json)
├── templates/                # HTML pages
│   ├── index.html
│   ├── login.html
│   ├── dashboard.html
│   ├── detect.html
│   ├── emergency.html
│   └── admin/                # Admin panel pages
│
├── uploads/                  # Uploaded images (auto-created)
├── requirements.txt          # Python dependencies
├── pytest.ini                # Test configuration
└── run_app.bat               # One-click start for Windows
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.9 or higher
- pip
- A MongoDB database (local or MongoDB Atlas)
- (Optional) Firebase project and OpenWeather API key

### Installation

**1. Clone the repository**
```bash
git clone https://github.com/szia2945-hue/Disaster-backend.git
cd Disaster-backend
```

**2. Create and activate a virtual environment**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Configure environment variables**

Create a `.env` file in the project root:

```env
SECRET_KEY=your-long-random-secret-key
MONGO_URI=your-mongodb-connection-string
OPENWEATHER_API_KEY=your-openweather-api-key
SESSION_COOKIE_SECURE=false
```

> Set `SESSION_COOKIE_SECURE=true` only when the app is served over HTTPS.
> Add your email and SMS credentials as required by `alert_module.py`.
> For Firebase, place your `firebase-key.json` in the project root.

**5. Run the application**

```bash
python app.py
```

Or simply double-click **`run_app.bat`** on Windows.

The app runs at **http://127.0.0.1:5000**. The terminal also prints a mobile URL, and you can scan the QR code at `/qr` to open it on your phone (same Wi-Fi network).

> 💡 **First run:** go to `/login` and sign up. The **first account created automatically becomes the Admin.**

### Running Tests

```bash
pytest
```

---

## 👥 User Roles

| Role | Access |
|------|--------|
| **Admin** | Full control: users, roles, audit logs, and everything below |
| **NDMA** | Admin panel: teams, authorities, notifications, history, analytics, reports |
| **Rescue 1122** | Same staff access as NDMA |
| **Public User** | Detection, emergency tools and dashboard |

---

## 📡 API Reference

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/signup` | Create an account |
| POST | `/api/login` | Log in |
| POST | `/api/logout` | Log out |
| POST | `/api/forgot-password` | Reset password by email |
| GET | `/api/me` | Get the current user |

### Detection and Alerts
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/predict` | Upload an image and get the AI prediction |
| GET | `/api/pending-alerts` | List alerts waiting for confirmation |
| POST | `/confirm-alert/<id>` | Confirm an alert and send SMS / email |
| POST | `/reject-alert/<id>` | Reject an alert (nothing is sent) |
| GET | `/dashboard-data` | Latest confirmed alerts |

### Emergency and Monitoring
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/sos` | Send an SOS alert |
| GET | `/get-location` | Detect the current location |
| POST | `/location-update` | Save a location update |
| GET | `/get-location-history` | Recent location history |
| GET | `/sensor-status` | Sensor readings and analysis |
| GET | `/storm-check` | Storm risk from weather data |
| GET | `/satellite-data` | Satellite disaster data |
| POST | `/push-notify` | Save a push notification |
| GET | `/notification-history` | Recent notifications |

### Admin Panel (staff roles)
| Route | Description |
|-------|-------------|
| `/admin` | Overview |
| `/admin/users` | User management (Admin only) |
| `/admin/teams` | Rescue teams |
| `/admin/authorities` | Authorities who receive alerts |
| `/admin/notifications` | Notification center |
| `/admin/history` | Disaster history |
| `/admin/analytics` | Analytics charts |
| `/admin/predictions` | AI prediction history |
| `/admin/weather` | Weather forecasting |
| `/admin/satellite-monitor` | Satellite monitoring |
| `/admin/gallery` | Uploaded image gallery |
| `/admin/audit-logs` | Audit logs (Admin only) |
| `/admin/reports` | Export PDF / Excel reports |

---

## 📋 Use Cases and Testing

The system was analysed and designed around **18 use cases** and verified with **21 test cases**, all documented in the project report.

### Use Cases

| ID | Use Case | ID | Use Case |
|----|----------|----|----------|
| UC-01 | User Registration (Sign Up) | UC-10 | Sensor Data and Weather Forecast |
| UC-02 | User Login (Sign In) | UC-11 | Manage Authorities |
| UC-03 | Password Recovery | UC-12 | Manage Rescue Teams |
| UC-04 | Disaster Detection | UC-13 | Manage Users |
| UC-05 | Confirm Alert (Authorize Dispatch) | UC-14 | Generate Reports (PDF / Excel) |
| UC-06 | Reject Alert (False Alarm) | UC-15 | Manage Notifications |
| UC-07 | View Dashboard and Alert History | UC-16 | Audit Logs |
| UC-08 | SOS Emergency Alert | UC-17 | QR Code Generation |
| UC-09 | Nearby Help (Hospitals / Rescue) | UC-18 | PWA Service Worker |

### Test Coverage

| Area | Test Cases |
|------|------------|
| Authentication | TC-01 Registration, TC-02 Login, TC-03 Password Recovery |
| AI Detection | TC-04 Image Upload, TC-05 Classification Accuracy, TC-10 Sensor Anomaly Detection (ML) |
| Alerts | TC-06 Confirm Alert and Send SMS / Email / Push, TC-07 Reject False Alert, TC-20 Duplicate Alert Prevention (Cooldown) |
| Emergency Tools | TC-08 SOS Alert, TC-09 Nearby Help Finder, TC-16 IP-Based Location, TC-17 Storm / Weather Analysis |
| Admin Panel | TC-11 Authorities, TC-12 Update User Role, TC-13 Deactivate User, TC-21 Rescue Teams |
| Reports | TC-14 PDF Report, TC-15 Excel Report |
| System | TC-18 PWA Service Worker, TC-19 QR Code Generation |

Automated tests can be run with `pytest`.

---

## 📚 Project Documentation

The full Final Year Project report is available in the `docs/` folder:

📄 **[FYP Documentation (PDF)](docs/FYP_Documentation.pdf)**

| Chapter | Contents |
|---------|----------|
| 1. Introduction | Background, problem statement, proposed solution, objectives, scope, stakeholders, features, tools and technologies |
| 2. System Analysis | Use case model, system sequence diagrams, domain model, activity diagram, non-functional requirements, SDLC model |
| 3. System Design | Class diagram, entity relationship diagram (ERD), software architecture |
| 4. Implementation | Authentication and roles, AI disaster detection, sensor ML anomaly detection, human confirmation, multi-channel alerts, location tracking, SOS, nearby help, admin panel, PWA and offline support, reporting, security |
| 5. Testing | Functional test cases and non-functional testing |
| 6. Conclusion | Summary of results and future work |
| 7. User Manual | Step-by-step guide for every screen |

---

## 🔐 Security

- Passwords are hashed with Werkzeug (never stored in plain text)
- **CSRF protection** on all state-changing admin requests
- **Rate limiting** on login, signup, prediction and SOS endpoints
- HTTP-only, SameSite session cookies with an 8-hour lifetime
- Role-based access control (RBAC) on all admin routes
- Security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`)
- Full **audit log** of important actions
- Secure filenames and file type checks for image uploads

---

## 📸 Screenshots

> Add your screenshots in a `screenshots/` folder and update the paths below.

| Home Page | AI Detection |
|:---------:|:------------:|
| ![Home](screenshots/home.png) | ![Detect](screenshots/detect.png) |

| Confirm Alert | Admin Dashboard |
|:-------------:|:---------------:|
| ![Confirm](screenshots/confirm.png) | ![Admin](screenshots/admin.png) |

| Analytics | Mobile View |
|:---------:|:-----------:|
| ![Analytics](screenshots/analytics.png) | ![Mobile](screenshots/mobile.png) |

---

## 🔮 Future Improvements

- Store pending alerts in a database so they survive a server restart
- Real-time video and CCTV stream analysis
- Native mobile app using the included TFLite model
- Multi-language support (English / Urdu)
- Predictive models using historical disaster and weather data
- Deployment on a cloud server with HTTPS

---

## 🎓 Team

| | |
|---|---|
| **Project Title** | AI-Based Disaster Detection & Emergency Response System |
| **Developers** | Saqib Zia (855-FOC/BSIT/F22A), Farhan Jamil (846-FOC/BSIT/F22) |
| **Supervisor** | Mr. Tahir Hussain |
| **Program** | BS Information Technology (BSIT) |
| **Faculty** | Faculty of Computing (FOC) |
| **University** | International Islamic University, Islamabad (IIUI) |
| **Batch** | Fall 2022 |

---

## 📄 License

This project was developed for academic purposes as a Final Year Project.
Licensed under the **MIT License**. See the `LICENSE` file for details.

---

<div align="center">

⭐ If you found this project useful, please give it a star!

</div> 
