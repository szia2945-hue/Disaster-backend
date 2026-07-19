import os
import numpy as np
import cv2
from tensorflow.keras.models import load_model

# ==========================================================
# Trained Disaster Detection Model Load
# ==========================================================
# Path to the .keras file — this must sit in the same folder as this
# ai_analysis.py file. Change this only if you move the model elsewhere.
MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "natural_disaster.keras")

try:
    trained_model = load_model(MODEL_PATH)
    print("✅ Trained Disaster Detection Model loaded successfully!")
except Exception as e:
    print(f"⚠️ Trained model load failed: {e}")
    trained_model = None

# Second, smaller model: only decides Disaster vs Normal. This runs first,
# as a gatekeeper, so that random/everyday photos never even reach the
# 4-class model (which was never trained on a "Normal" option and would
# otherwise always be forced to pick one of its 4 disaster classes).
BINARY_MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "disaster_binary.keras")

try:
    binary_model = load_model(BINARY_MODEL_PATH)
    print("✅ Binary Disaster/Normal Gatekeeper Model loaded successfully!")
except Exception as e:
    print(f"⚠️ Binary model load failed: {e}")
    binary_model = None

# Order matters here — it must match the alphabetical class order the
# model was trained with (Cyclone, Earthquake, Flood, Wildfire).
CLASSES = ["Cyclone", "Earthquake", "Flood", "Wildfire"]

# Order for the binary gatekeeper model (alphabetical: Disaster, Normal).
BINARY_CLASSES = ["Disaster", "Normal"]

# Maps the model's raw class names to the keys used in DISASTER_DB below.
CLASS_TO_DB_KEY = {
    "Cyclone":    "cyclone",
    "Earthquake": "earthquake",
    "Flood":      "flood",
    "Wildfire":   "fire",
}

# ==========================================================
# DISASTER DATABASE
# ==========================================================
DISASTER_DB = {
    "fire": {
        "icon": "🔥",
        "name": "Fire / Wildfire",
        "captions": {
            "Critical": "🔥 CRITICAL FIRE DETECTED — Large-scale blaze with rapid spread. Buildings and lives at extreme risk. Immediate evacuation required.",
            "High":     "🔥 HIGH ALERT: Active fire detected with significant spread potential. Emergency services are being mobilized.",
            "Medium":   "🔥 Fire activity detected. Situation is being monitored. Firefighting teams are on standby."
        },
        "response": {
            "Critical": "🚨 NATIONAL DISASTER declared. All fire brigades, NDMA, and civil defense have been notified. Mass evacuation orders issued.",
            "High":     "⚠️ EMERGENCY response activated. Fire Brigade and Rescue 1122 dispatched. Area cordoned off.",
            "Medium":   "📢 Fire Risk alert issued. Local fire stations put on standby. Monitoring continues."
        },
        "authorities": [
            {"name": "Fire Brigade",    "role": "Primary firefighting and containment",    "number": "16"},
            {"name": "Rescue 1122",     "role": "Emergency rescue and medical aid",        "number": "1122"},
            {"name": "NDMA",            "role": "National disaster coordination",          "number": "1700"},
            {"name": "Civil Defense",   "role": "Evacuation and public safety",            "number": "021-99251390"},
            {"name": "Pakistan Army",   "role": "Large-scale disaster support",            "number": "042-99220220"},
            {"name": "WAPDA / LESCO",   "role": "Emergency power shutoff in fire zone",    "number": "118"}
        ],
        "impact": {
            "Critical": {
                "affected_radius":     "5-10 km",
                "estimated_displaced": "10,000+",
                "help_needed": [
                    "Firefighting teams", "Medical units",
                    "Evacuation buses", "Temporary shelters",
                    "Food & water supply"
                ]
            },
            "High": {
                "affected_radius":     "1-5 km",
                "estimated_displaced": "1,000-5,000",
                "help_needed": [
                    "Fire trucks", "Ambulances",
                    "Rescue teams", "Temporary shelter"
                ]
            },
            "Medium": {
                "affected_radius":     "< 1 km",
                "estimated_displaced": "< 500",
                "help_needed": [
                    "Fire patrol units", "Medical standby"
                ]
            }
        }
    },

    "flood": {
        "icon": "🌊",
        "name": "Flood / Flash Flood",
        "captions": {
            "Critical": "🌊 CRITICAL FLOOD — Massive inundation detected. Infrastructure severely compromised. Immediate evacuation of low-lying areas required.",
            "High":     "🌊 HIGH ALERT: Significant flooding detected. Roads submerged, properties at risk. Emergency services mobilizing.",
            "Medium":   "🌊 Flood risk detected. Water levels rising. Residents in flood-prone areas advised to stay alert."
        },
        "response": {
            "Critical": "🚨 NATIONAL DISASTER declared. NDMA, Pakistan Army, and Navy rescue teams deployed. All flood barriers activated.",
            "High":     "⚠️ EMERGENCY response activated. PDMA and rescue teams dispatched. Evacuation of riverside areas underway.",
            "Medium":   "📢 Flood Warning issued. Provincial Disaster Authority monitoring water levels. Drainage teams on standby."
        },
        "authorities": [
            {"name": "NDMA",                    "role": "National flood disaster coordination",       "number": "1700"},
            {"name": "PDMA",                    "role": "Provincial disaster management authority",  "number": "0800-02542"},
            {"name": "Rescue 1122",             "role": "Water rescue and evacuation",               "number": "1122"},
            {"name": "Pakistan Army Corps",     "role": "Large-scale evacuation and rescue",         "number": "042-99220220"},
            {"name": "Pakistan Navy",           "role": "Boat rescue operations",                    "number": "021-48506010"},
            {"name": "WASA",                    "role": "Drainage and sewage emergency management",  "number": "042-111-009-272"},
            {"name": "Pakistan Meteorological", "role": "Flood forecasting and weather updates",     "number": "051-9250363"}
        ],
        "impact": {
            "Critical": {
                "affected_radius":     "20-50 km",
                "estimated_displaced": "50,000+",
                "help_needed": [
                    "Rescue boats", "Helicopters",
                    "Temporary camps", "Clean water",
                    "Food rations", "Medical teams",
                    "Livestock rescue"
                ]
            },
            "High": {
                "affected_radius":     "5-20 km",
                "estimated_displaced": "5,000-20,000",
                "help_needed": [
                    "Rescue boats", "Evacuation vehicles",
                    "Emergency shelters", "Food & water"
                ]
            },
            "Medium": {
                "affected_radius":     "1-5 km",
                "estimated_displaced": "< 2,000",
                "help_needed": [
                    "Drainage teams", "Sandbags",
                    "Medical standby"
                ]
            }
        }
    },

    "earthquake": {
        "icon": "🏚️",
        "name": "Earthquake / Seismic Activity",
        "captions": {
            "Critical": "🏚️ CRITICAL EARTHQUAKE — Massive structural collapse detected. High casualties expected. Search and rescue operations must begin immediately.",
            "High":     "🏚️ HIGH ALERT: Significant earthquake damage detected. Buildings collapsed, people trapped. Emergency rescue teams deploying.",
            "Medium":   "🏚️ Earthquake damage detected. Structural assessment underway. Rescue teams on standby."
        },
        "response": {
            "Critical": "🚨 NATIONAL DISASTER declared. Pakistan Army, NDMA, and international rescue teams mobilized. All hospitals on emergency alert.",
            "High":     "⚠️ EMERGENCY response activated. Rescue 1122 and PDMA deploying heavy rescue equipment.",
            "Medium":   "📢 Earthquake alert issued. Structural engineers and rescue teams conducting assessments."
        },
        "authorities": [
            {"name": "Rescue 1122",             "role": "Primary search and rescue operations",        "number": "1122"},
            {"name": "NDMA",                    "role": "National earthquake disaster coordination",   "number": "1700"},
            {"name": "PDMA",                    "role": "Provincial rescue coordination",              "number": "0800-02542"},
            {"name": "Pakistan Army",           "role": "Heavy rescue, medical, logistics support",    "number": "042-99220220"},
            {"name": "PMD Seismology Centre",   "role": "Earthquake monitoring and aftershock alerts", "number": "051-9250363"},
            {"name": "PESCO / LESCO",           "role": "Emergency power safety and shutoff",          "number": "118"},
            {"name": "SNGPL / SSGC",            "role": "Emergency gas line shutoff",                  "number": "1199"},
            {"name": "All Hospitals Emergency", "role": "Mass casualty management",                    "number": "115"}
        ],
        "impact": {
            "Critical": {
                "affected_radius":     "50-100 km",
                "estimated_displaced": "100,000+",
                "help_needed": [
                    "Heavy rescue machinery", "Search dogs",
                    "Field hospitals", "Blood supply",
                    "Tents & blankets", "Food rations",
                    "International aid"
                ]
            },
            "High": {
                "affected_radius":     "10-50 km",
                "estimated_displaced": "10,000-50,000",
                "help_needed": [
                    "Rescue teams", "Medical units",
                    "Temporary shelters", "Structural engineers"
                ]
            },
            "Medium": {
                "affected_radius":     "< 10 km",
                "estimated_displaced": "< 5,000",
                "help_needed": [
                    "Assessment teams", "Medical standby",
                    "Rescue equipment"
                ]
            }
        }
    },

    "cyclone": {
        "icon": "🌀",
        "name": "Cyclone / Storm",
        "captions": {
            "Critical": "🌀 CRITICAL CYCLONE — Category-level storm system detected. Extreme winds and flooding imminent. Immediate coastal and inland evacuation required.",
            "High":     "🌀 HIGH ALERT: Major storm system detected. Strong winds and heavy rainfall causing widespread damage.",
            "Medium":   "🌀 Storm activity detected. Strong winds and rainfall expected. Residents advised to stay indoors."
        },
        "response": {
            "Critical": "🚨 NATIONAL DISASTER declared. Pakistan Meteorological, NDMA, Navy, and Coast Guards fully activated.",
            "High":     "⚠️ EMERGENCY response activated. PDMA and rescue teams deployed. Coastal communities being evacuated.",
            "Medium":   "📢 Storm Warning issued. Met Office monitoring storm track. Emergency services on standby."
        },
        "authorities": [
            {"name": "Pakistan Meteorological Dept", "role": "Storm tracking and public warnings",        "number": "051-9250363"},
            {"name": "NDMA",                         "role": "National storm disaster coordination",     "number": "1700"},
            {"name": "PDMA",                         "role": "Provincial evacuation and relief",         "number": "0800-02542"},
            {"name": "Pakistan Navy",                "role": "Coastal rescue and maritime safety",        "number": "021-48506010"},
            {"name": "Pakistan Coast Guards",        "role": "Coastal community evacuation",              "number": "021-99244400"},
            {"name": "Rescue 1122",                  "role": "Ground rescue and medical aid",            "number": "1122"},
            {"name": "WAPDA",                        "role": "Emergency power infrastructure protection", "number": "118"},
            {"name": "Civil Aviation Authority",     "role": "Airport closure and flight safety",         "number": "051-9272032"}
        ],
        "impact": {
            "Critical": {
                "affected_radius":     "100-300 km",
                "estimated_displaced": "200,000+",
                "help_needed": [
                    "Coastal evacuation", "Storm shelters",
                    "Food & water", "Rescue boats",
                    "Medical teams", "Power restoration teams",
                    "Debris clearance"
                ]
            },
            "High": {
                "affected_radius":     "30-100 km",
                "estimated_displaced": "20,000-100,000",
                "help_needed": [
                    "Evacuation vehicles", "Emergency shelters",
                    "Rescue teams", "Medical standby"
                ]
            },
            "Medium": {
                "affected_radius":     "< 30 km",
                "estimated_displaced": "< 10,000",
                "help_needed": [
                    "Storm shelters", "Emergency power teams",
                    "Monitoring units"
                ]
            }
        }
    }
}


def get_disaster_info(disaster_type, severity_key):
    db_entry = DISASTER_DB.get(disaster_type)
    if not db_entry:
        return None

    impact = db_entry["impact"].get(
        severity_key,
        db_entry["impact"]["Medium"]
    )

    return {
        "icon":                 db_entry["icon"],
        "name":                 db_entry["name"],
        "caption":              db_entry["captions"].get(
                                    severity_key,
                                    db_entry["captions"]["Medium"]
                                ),
        "response":             db_entry["response"].get(
                                    severity_key,
                                    db_entry["response"]["Medium"]
                                ),
        "authorities":          db_entry["authorities"],
        "impact":               impact,
        "help_needed":          impact["help_needed"],
        "affected_radius":      impact["affected_radius"],
        "estimated_displaced":  impact["estimated_displaced"]
    }


def classify_disaster(image_path):
    """
    Deprecated/fallback classifier. Kept only so nothing else in the app
    breaks if it's still imported somewhere. Delegates to cascade_predict.
    """
    result = cascade_predict(image_path)
    return [{"label": result.get("label", "error"), "score": result.get("score", 0.0)}]


def _preprocess_image(image_path):
    """Same preprocessing both models were trained with: BGR->RGB, resize to 224x224."""
    image = cv2.imread(image_path)
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    image = cv2.resize(image, (224, 224))
    image = image.astype("float32")
    image = np.expand_dims(image, axis=0)  # shape becomes (1, 224, 224, 3)
    return image


def cascade_predict(image_path):
    """
    Two-stage AI prediction:

      Stage 1 (gatekeeper): disaster_binary.keras decides Disaster vs Normal.
      This model was trained on real disaster photos AND thousands of
      everyday/normal images (buildings, streets, nature, etc.), so it can
      actually recognize "this isn't a disaster" instead of being forced
      to guess.

      Stage 2 (classifier): only runs if Stage 1 says "Disaster". Then
      natural_disaster.keras (trained only on Cyclone/Earthquake/Flood/
      Wildfire) decides which specific disaster type it is.
    """
    if binary_model is None or trained_model is None:
        return {
            "label": "error",
            "score": 0.0,
            "is_disaster": False,
            "disaster_info": None
        }

    try:
        image = _preprocess_image(image_path)

        # ---- Stage 1: Disaster vs Normal ----
        binary_preds = binary_model.predict(image, verbose=0)[0]
        binary_probs = {BINARY_CLASSES[i]: float(binary_preds[i]) * 100 for i in range(len(BINARY_CLASSES))}

        print("🔍 GATEKEEPER (Disaster vs Normal) BREAKDOWN:")
        for cls in BINARY_CLASSES:
            print(f"    {cls:10s}: {binary_probs[cls]:5.1f}%")

        disaster_confidence = binary_probs["Disaster"]

        # Tune this if you're seeing too many false positives/negatives.
        MIN_GATE_CONFIDENCE = 70.0

        if disaster_confidence < MIN_GATE_CONFIDENCE:
            print(f"✅ Gatekeeper says NORMAL ({100 - disaster_confidence:.1f}% confidence)")
            return {
                "label":         "normal",
                "score":         100 - disaster_confidence,
                "is_disaster":   False,
                "raw_label":     "a photo of a safe normal environment",
                "disaster_info": None
            }

        # ---- Stage 2: Which disaster type? ----
        preds = trained_model.predict(image, verbose=0)[0]
        class_probs = {CLASSES[i]: float(preds[i]) * 100 for i in range(len(CLASSES))}

        predicted_class = max(class_probs, key=class_probs.get)
        score = class_probs[predicted_class]
        db_key = CLASS_TO_DB_KEY[predicted_class]

        print("🔍 DISASTER TYPE BREAKDOWN:")
        for cls in CLASSES:
            marker = " <-- TOP" if cls == predicted_class else ""
            print(f"    {cls:12s}: {class_probs[cls]:5.1f}%{marker}")

        if score > 90:
            severity_key = "Critical"
        elif score > 75:
            severity_key = "High"
        else:
            severity_key = "Medium"

        info = get_disaster_info(db_key, severity_key)

        print(
            f"🚨 Detected: {db_key.upper()} | "
            f"Gate confidence: {disaster_confidence:.1f}% | "
            f"Type confidence: {score:.1f}% | Severity: {severity_key}"
        )

        return {
            "label":         db_key,
            "score":         score,
            "is_disaster":   True,
            "raw_label":     f"a photo of a {db_key} disaster",
            "severity_key":  severity_key,
            "disaster_info": info
        }

    except Exception as e:
        print(f"❌ Cascade prediction failed: {e}")
        return {
            "label": "error",
            "score": 0.0,
            "is_disaster": False,
            "disaster_info": None
        }