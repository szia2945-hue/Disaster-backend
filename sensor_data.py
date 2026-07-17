import random
import numpy as np

# ML Library
try:
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler
    SKLEARN_AVAILABLE = True
    print("✅ scikit-learn loaded for sensor ML")
except ImportError:
    SKLEARN_AVAILABLE = False
    print("⚠️ scikit-learn not found — pip install scikit-learn")

# ============================================================
# TRAINING DATA — normal sensor readings (historical simulation)
# In production: replace with real historical CSV data
# Format: [water_level, seismic_activity, temperature, humidity]
# ============================================================
NORMAL_TRAINING_DATA = [
    # Normal rainy season
    [3.2, 0.8, 28.0, 75.0], [2.8, 1.1, 27.5, 78.0], [3.5, 0.6, 29.0, 72.0],
    [2.1, 0.9, 30.0, 68.0], [3.8, 1.3, 26.5, 80.0], [2.5, 0.7, 28.5, 74.0],
    # Normal summer
    [1.5, 0.5, 38.0, 25.0], [1.8, 0.8, 37.5, 28.0], [2.0, 0.6, 39.0, 22.0],
    [1.3, 0.4, 36.0, 30.0], [1.6, 0.9, 38.5, 26.0], [2.2, 0.7, 37.0, 24.0],
    # Normal winter
    [2.0, 0.6, 18.0, 55.0], [1.9, 0.8, 19.5, 58.0], [2.3, 0.5, 17.0, 60.0],
    [1.7, 0.7, 20.0, 52.0], [2.1, 0.9, 18.5, 57.0], [1.8, 0.6, 19.0, 54.0],
    # Normal spring
    [2.8, 0.7, 25.0, 65.0], [3.0, 1.0, 24.5, 67.0], [2.6, 0.8, 26.0, 63.0],
    [2.9, 0.6, 25.5, 66.0], [3.1, 0.9, 24.0, 68.0], [2.7, 0.7, 26.5, 64.0],
    # More normal variations
    [4.0, 1.2, 32.0, 60.0], [3.5, 0.8, 33.0, 55.0], [4.2, 1.0, 31.0, 62.0],
    [3.8, 0.9, 32.5, 58.0], [4.1, 1.1, 31.5, 61.0], [3.6, 0.7, 33.5, 57.0],
    [1.0, 0.3, 22.0, 45.0], [1.2, 0.5, 23.0, 48.0], [0.8, 0.4, 21.0, 43.0],
    [1.1, 0.6, 22.5, 47.0], [0.9, 0.3, 23.5, 44.0], [1.3, 0.5, 21.5, 46.0],
]

# ============================================================
# ML MODEL — Isolation Forest
# contamination=0.1 means 10% of data expected as anomalies
# ============================================================
ml_model  = None
ml_scaler = None

def train_model():
    global ml_model, ml_scaler

    if not SKLEARN_AVAILABLE:
        return False

    try:
        X = np.array(NORMAL_TRAINING_DATA)

        # Normalize features
        ml_scaler = StandardScaler()
        X_scaled  = ml_scaler.fit_transform(X)

        # Train Isolation Forest
        ml_model = IsolationForest(
            n_estimators=100,
            contamination=0.1,
            random_state=42,
            max_samples='auto'
        )
        ml_model.fit(X_scaled)
        print("✅ Isolation Forest model trained successfully!")
        return True

    except Exception as e:
        print(f"❌ ML training failed: {e}")
        return False

# Train on import
train_model()

# ============================================================
# ANOMALY SCORE
# Returns: score between 0-100 (higher = more anomalous)
# ============================================================
def get_anomaly_score(water_level, seismic, temperature, humidity):
    if not SKLEARN_AVAILABLE or ml_model is None or ml_scaler is None:
        return None

    try:
        sample   = np.array([[water_level, seismic, temperature, humidity]])
        scaled   = ml_scaler.transform(sample)

        # decision_function: more negative = more anomalous
        raw_score = ml_model.decision_function(scaled)[0]

        # Convert to 0-100 scale (0=normal, 100=extreme anomaly)
        # Typical range is -0.5 to 0.5
        normalized = max(0, min(100, (-raw_score + 0.5) * 100))
        return round(normalized, 1)

    except Exception as e:
        print(f"❌ Anomaly score error: {e}")
        return None

# ============================================================
# GET SENSOR READINGS (simulated — replace with real hardware)
# ============================================================
def get_sensor_readings():
    return {
        "water_level":       round(random.uniform(0, 10),  2),
        "seismic_activity":  round(random.uniform(0, 7),   2),
        "temperature":       round(random.uniform(15, 45), 1),
        "humidity":          round(random.uniform(10, 90), 1)
    }

# ============================================================
# ANALYZE SENSORS — Rule-based + ML combined
# ============================================================
def analyze_sensors(sensor_data):
    alerts   = []
    wl  = sensor_data.get("water_level",      0)
    sa  = sensor_data.get("seismic_activity", 0)
    tmp = sensor_data.get("temperature",      0)
    hum = sensor_data.get("humidity",         0)

    # ---- STEP 1: Rule-based thresholds (fast, reliable) ----
    if wl > 7:
        alerts.append({
            "type":     "flood_risk",
            "severity": "Critical" if wl > 8.5 else "High",
            "reason":   f"Water level {wl}m exceeds safe limit (7m)",
            "sensor":   "water_level",
            "value":    wl
        })
    elif wl > 5:
        alerts.append({
            "type":     "flood_watch",
            "severity": "Medium",
            "reason":   f"Water level {wl}m rising — monitoring required",
            "sensor":   "water_level",
            "value":    wl
        })

    if sa > 5:
        alerts.append({
            "type":     "earthquake_risk",
            "severity": "Critical" if sa > 6 else "High",
            "reason":   f"Seismic activity {sa} Richter — earthquake risk",
            "sensor":   "seismic_activity",
            "value":    sa
        })
    elif sa > 3:
        alerts.append({
            "type":     "seismic_watch",
            "severity": "Medium",
            "reason":   f"Seismic activity {sa} — elevated tremor detected",
            "sensor":   "seismic_activity",
            "value":    sa
        })

    if tmp > 40 and hum < 15:
        alerts.append({
            "type":     "fire_risk",
            "severity": "Critical" if tmp > 43 else "High",
            "reason":   f"Temp {tmp}°C + Humidity {hum}% — extreme fire conditions",
            "sensor":   "temperature",
            "value":    tmp
        })
    elif tmp > 38 and hum < 20:
        alerts.append({
            "type":     "fire_watch",
            "severity": "Medium",
            "reason":   f"Temp {tmp}°C + Humidity {hum}% — fire conditions developing",
            "sensor":   "temperature",
            "value":    tmp
        })

    # ---- STEP 2: ML Anomaly Detection ----
    anomaly_score = get_anomaly_score(wl, sa, tmp, hum)

    ml_result = {
        "model":         "Isolation Forest",
        "anomaly_score": anomaly_score,
        "status":        "unavailable"
    }

    if anomaly_score is not None:
        if anomaly_score > 70:
            ml_result["status"]   = "ANOMALY DETECTED"
            ml_result["severity"] = "High"
            ml_result["message"]  = f"ML model detected unusual sensor pattern (score: {anomaly_score})"
            # Add ML alert if no rule-based alert already
            if not alerts:
                alerts.append({
                    "type":     "ml_anomaly",
                    "severity": "High",
                    "reason":   f"ML detected abnormal sensor combination (anomaly score: {anomaly_score})",
                    "sensor":   "combined",
                    "value":    anomaly_score
                })
        elif anomaly_score > 45:
            ml_result["status"]   = "SUSPICIOUS"
            ml_result["severity"] = "Medium"
            ml_result["message"]  = f"Sensor readings slightly unusual (score: {anomaly_score})"
        else:
            ml_result["status"]   = "NORMAL"
            ml_result["severity"] = "Low"
            ml_result["message"]  = f"All sensor readings within normal range (score: {anomaly_score})"

    # ---- FINAL RESULT ----
    if not alerts:
        alerts.append({
            "type":     "normal",
            "severity": "Low",
            "reason":   "All sensors within safe thresholds",
            "sensor":   "all",
            "value":    0
        })

    return {
        "alerts":    alerts,
        "ml_result": ml_result,
        "summary": {
            "total_alerts":    len([a for a in alerts if a["type"] != "normal"]),
            "highest_severity": _get_highest_severity(alerts),
            "ml_score":        anomaly_score
        }
    }

def _get_highest_severity(alerts):
    order = ["Critical", "High", "Medium", "Low"]
    for sev in order:
        if any(a.get("severity") == sev for a in alerts):
            return sev
    return "Low"

# ============================================================
# WEATHER STORM ANALYSIS (unchanged)
# ============================================================
def analyze_weather_for_storm(weather_data):
    wind = 0
    try:
        wind = weather_data.get("wind", {}).get("speed", 0)
    except Exception:
        wind = 0

    desc = ""
    try:
        desc = weather_data.get("weather", [{}])[0].get("description", "").lower()
    except Exception:
        desc = ""

    if wind > 20 or "storm" in desc or "cyclone" in desc:
        return {"type": "storm_risk", "severity": "High",   "wind_speed": wind}
    elif wind > 13:
        return {"type": "storm_risk", "severity": "Medium", "wind_speed": wind}
    elif wind > 8:
        return {"type": "storm_risk", "severity": "Low",    "wind_speed": wind}
    return {"type": "normal", "severity": "Low", "wind_speed": wind}