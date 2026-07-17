import torch
from PIL import Image
from transformers import CLIPProcessor, CLIPModel

# ==========================================================
# CLIP Model Load
# ==========================================================
model_name = "openai/clip-vit-base-patch32"
try:
    clip_model     = CLIPModel.from_pretrained(model_name)
    clip_processor = CLIPProcessor.from_pretrained(model_name)
    print("✅ CLIP Zero-Shot Model loaded successfully!")
except Exception as e:
    print(f"⚠️ CLIP load failed: {e}")
    clip_model     = None
    clip_processor = None

# ==========================================================
# CANDIDATE LABELS — More specific for better accuracy
# ==========================================================
CANDIDATE_LABELS = [
    # ── Disasters ──
    "a photo of a massive uncontrolled fire burning buildings with flames and smoke spreading",
    "a photo of a wildfire burning a large area of forest out of control",
    "a photo of a flood with water submerging streets houses and cars",
    "a photo of a flash flood with rushing brown water covering roads",
    "a photo of earthquake damage with collapsed buildings and rubble",
    "a photo of destroyed buildings after an earthquake with debris",
    "a photo of a cyclone or hurricane with dark clouds and strong winds",
    "a photo of a storm with heavy rain strong winds and destruction",
    # ── Normal / Safe ──
    "a photo of a small controlled campfire or bonfire for cooking or camping at night",
    "a photo of a candle, fireplace, stove, or barbecue grill with a small contained flame",
    "a photo of a normal street with people walking",
    "a photo of a vehicle like truck or car on a road",
    "a photo of green trees and nature landscape",
    "a photo of a building or house in good condition",
    "a photo of a person or crowd of people",
    "a photo of food or everyday objects",
    "a photo of a safe normal environment",
    "a photo of clear sky and sunny weather",
    "a photo of a calm river, lake, or beach with normal water levels",
    "a photo of a quiet forest or campsite with no fire or damage"
]

# Which candidate labels count as "disaster" evidence vs "normal" evidence.
# Matched by exact index below (built once at import time) instead of fragile
# substring checks, since substring matching on full sentences was matching
# words like "flames"/"burning" inside the sentence text itself.
DISASTER_LABEL_TYPES = {
    0: "fire", 1: "fire",
    2: "flood", 3: "flood",
    4: "earthquake", 5: "earthquake",
    6: "cyclone", 7: "cyclone",
}
NORMAL_LABEL_INDICES = set(range(8, len(CANDIDATE_LABELS)))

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
    Deprecated/fallback zero-shot classification.
    Runs basic CLIP classification over candidate labels.
    """
    if clip_model is None or clip_processor is None:
        return [{"label": "fire", "score": 50.0}]
    try:
        image  = Image.open(image_path).convert("RGB")
        inputs = clip_processor(
            text=CANDIDATE_LABELS,
            images=image,
            return_tensors="pt",
            padding=True
        )
        with torch.no_grad():
            outputs          = clip_model(**inputs)
            logits_per_image = outputs.logits_per_image
            probs            = logits_per_image.softmax(dim=1)

        results = []
        for i, label in enumerate(CANDIDATE_LABELS):
            results.append({
                "label": label,
                "score": probs[0][i].item() * 100
            })
        results.sort(key=lambda x: x["score"], reverse=True)
        return results
    except Exception as e:
        print(f"❌ CLIP error: {e}")
        return [{"label": "error", "score": 0.0}]


def cascade_predict(image_path):
    """
    Robust AI Prediction Workflow using CLIP Prompt Ensembling.
    Groups candidate prompts by class, computes average class embeddings,
    calculates probabilities, and applies strict thresholds to eliminate false positives.
    """
    if clip_model is None or clip_processor is None:
        return {
            "label": "error",
            "score": 0.0,
            "is_disaster": False,
            "disaster_info": None
        }

    try:
        # Grouped prompts for prompt ensembling
        class_prompts = {
            "fire": [
                "a photo of a massive uncontrolled fire burning buildings with flames and smoke spreading",
                "a photo of a wildfire burning a large area of forest out of control",
                "a photo of an active fire disaster with bright red flames and black smoke",
                "a photo of a building engulfed in huge flames and smoke"
            ],
            "flood": [
                "a photo of a flood with water submerging streets houses and cars",
                "a photo of a flash flood with rushing brown water covering roads",
                "a photo of deep floodwaters covering buildings and infrastructure",
                "a photo of severe flooding disaster with water everywhere"
            ],
            "earthquake": [
                "a photo of earthquake damage with collapsed buildings and rubble",
                "a photo of destroyed buildings after an earthquake with debris",
                "a photo of earthquake destruction with cracked roads and collapsed concrete structures",
                "a photo of buildings collapsed into heaps of rubble after an earthquake"
            ],
            "cyclone": [
                "a photo of a cyclone or hurricane with dark clouds and strong winds",
                "a photo of a storm with heavy rain strong winds and destruction",
                "a photo of severe cyclone storm damage with fallen trees and high winds",
                "a photo of a powerful tropical storm or hurricane blowing roofs off buildings"
            ],
            "normal": [
                "a photo of a small controlled campfire or bonfire for cooking or camping at night",
                "a photo of a candle, fireplace, stove, or barbecue grill with a small contained flame",
                "a photo of a normal street with people walking",
                "a photo of a vehicle like truck or car on a road",
                "a photo of green trees and nature landscape",
                "a photo of a building or house in good condition",
                "a photo of a person or crowd of people",
                "a photo of food or everyday objects",
                "a photo of a safe normal environment",
                "a photo of clear sky and sunny weather",
                "a photo of a calm river, lake, or beach with normal water levels",
                "a photo of a quiet forest or campsite with no fire or damage"
            ]
        }

        # Flatten prompts and keep track of their classes
        flat_prompts = []
        prompt_class_map = []
        for cls, prompts in class_prompts.items():
            for p in prompts:
                flat_prompts.append(p)
                prompt_class_map.append(cls)

        image = Image.open(image_path).convert("RGB")
        inputs = clip_processor(
            text=flat_prompts,
            images=image,
            return_tensors="pt",
            padding=True
        )

        with torch.no_grad():
            # Get text and image features from CLIP
            image_features = clip_model.get_image_features(pixel_values=inputs['pixel_values'])
            text_features = clip_model.get_text_features(input_ids=inputs['input_ids'], attention_mask=inputs['attention_mask'])

            # Normalize features to unit length
            image_features = image_features / image_features.norm(dim=-1, keepdim=True)
            text_features = text_features / text_features.norm(dim=-1, keepdim=True)

            # Average the normalized embeddings for each class
            class_embeddings = []
            classes_ordered = ["fire", "flood", "earthquake", "cyclone", "normal"]
            for cls in classes_ordered:
                indices = [i for i, c in enumerate(prompt_class_map) if c == cls]
                cls_feats = text_features[indices]
                avg_feat = cls_feats.mean(dim=0)
                avg_feat = avg_feat / avg_feat.norm(dim=-1, keepdim=True)
                class_embeddings.append(avg_feat)

            class_embeddings = torch.stack(class_embeddings)  # Shape: (5, embedding_dim)

            # Calculate cosine similarities (dot product)
            logit_scale = clip_model.logit_scale.exp()
            similarities = torch.matmul(image_features, class_embeddings.t()) * logit_scale  # Shape: (1, 5)
            probs = similarities.softmax(dim=-1)[0]  # Shape: (5,)

        # Build results dictionary
        class_probs = {classes_ordered[i]: probs[i].item() * 100 for i in range(len(classes_ordered))}

        # Determine predicted class (highest probability)
        predicted_class = max(class_probs, key=class_probs.get)
        score = class_probs[predicted_class]
        normal_score = class_probs["normal"]

        # Classification thresholds:
        # 1. The predicted class must not be "normal".
        # 2. The predicted class probability must be >= 50.0% (random guess is 20%).
        # 3. The margin between the predicted class and the "normal" class must be >= 10.0%
        #    to ensure we are confident the image is not a normal scene.
        MIN_DISASTER_CONFIDENCE = 50.0
        MIN_MARGIN_OVER_NORMAL  = 10.0

        is_disaster = (
            predicted_class != "normal"
            and score >= MIN_DISASTER_CONFIDENCE
            and (score - normal_score) >= MIN_MARGIN_OVER_NORMAL
        )

        if is_disaster:
            # Calibrate severity based on the ensembled probability score
            if score > 80:
                severity_key = "Critical"
            elif score > 65:
                severity_key = "High"
            else:
                severity_key = "Medium"

            info = get_disaster_info(predicted_class, severity_key)

            print(
                f"🚨 Detected: {predicted_class.upper()} | "
                f"Confidence: {score:.1f}% | Normal score: {normal_score:.1f}% | "
                f"Severity: {severity_key}"
            )

            return {
                "label":         predicted_class,
                "score":         score,
                "is_disaster":   True,
                "raw_label":     f"a photo of a {predicted_class} disaster",
                "severity_key":  severity_key,
                "disaster_info": info
            }

        # Falls back to normal / safe if it fails any threshold
        print(
            f"✅ No disaster detected. Predicted: {predicted_class} ({score:.1f}%) | "
            f"Normal score: {normal_score:.1f}%"
        )
        return {
            "label":         "normal",
            "score":         normal_score,
            "is_disaster":   False,
            "raw_label":     "a photo of a safe normal environment",
            "disaster_info": None
        }

    except Exception as e:
        print(f"❌ CLIP ensembling prediction failed: {e}")
        return {
            "label": "error",
            "score": 0.0,
            "is_disaster": False,
            "disaster_info": None
        }