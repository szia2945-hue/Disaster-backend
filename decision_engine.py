def decide_severity(classification_result, confidence_threshold=60.0):
    """
    Takes classification output (list of dicts) and returns a decision dict.
    """
    if not classification_result:
        return {"disaster": "unknown", "severity": "Low", "confidence": 0, "alert_needed": False}

    top = classification_result[0]
    top_label = top["label"]
    top_score = top["score"] * 100  # percentage

    if top_score < confidence_threshold:
        return {
            "disaster": "inconclusive",
            "severity": "Low",
            "confidence": top_score,
            "alert_needed": False
        }

    # Default severity
    severity_map = {
        "flood": "Critical",
        "fire": "Critical",
        "earthquake damage": "Critical",
        "cyclone": "High",
        "normal scene": "No Disaster"
    }
    default = severity_map.get(top_label, "Medium")

    # Adjust by confidence
    if top_score > 95:
        final_severity = "Critical"
    elif top_score > 80:
        final_severity = "High"
    elif top_score > 65:
        final_severity = "Medium"
    else:
        final_severity = "Low"

    if top_label == "normal scene":
        final_severity = "No Disaster"
        alert = False
    else:
        alert = final_severity in ("Medium", "High", "Critical")

    return {
        "disaster": top_label,
        "severity": final_severity,
        "confidence": top_score,
        "alert_needed": alert
    }