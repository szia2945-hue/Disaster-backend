# satellite.py
# Dummy module for satellite data (No real API required)
import random
import datetime

def get_satellite_data():
    """
    Returns dummy satellite data for demo purposes.
    Coordinates are centered around Pakistan (30.3753, 69.3451)
    """
    disasters = []
    total = 0

    # --- Generate Fake Fires ---
    fires = []
    for i in range(random.randint(0, 2)):
        fires.append({
            "id": f"fire_{i}",
            "lat": 30.3753 + random.uniform(-2, 2),
            "lng": 69.3451 + random.uniform(-2, 2),
            "type": "fire",
            "severity": random.choice(["Low", "Medium", "High", "Critical"]),
            "timestamp": datetime.datetime.now().isoformat()
        })
    disasters.extend(fires)

    # --- Generate Fake Earthquakes ---
    earthquakes = []
    for i in range(random.randint(0, 1)):
        earthquakes.append({
            "id": f"eq_{i}",
            "lat": 30.3753 + random.uniform(-3, 3),
            "lng": 69.3451 + random.uniform(-3, 3),
            "type": "earthquake",
            "magnitude": round(random.uniform(4.5, 7.8), 1),
            "severity": random.choice(["Medium", "High", "Critical"]),
            "timestamp": datetime.datetime.now().isoformat()
        })
    disasters.extend(earthquakes)

    # --- Generate Fake Floods ---
    floods = []
    for i in range(random.randint(0, 2)):
        floods.append({
            "id": f"flood_{i}",
            "lat": 30.3753 + random.uniform(-1.5, 1.5),
            "lng": 69.3451 + random.uniform(-1.5, 1.5),
            "type": "flood",
            "severity": random.choice(["Medium", "High", "Critical"]),
            "timestamp": datetime.datetime.now().isoformat()
        })
    disasters.extend(floods)

    # --- Generate Fake Cyclones ---
    cyclones = []
    if random.random() > 0.7: # 30% chance of cyclone
        cyclones.append({
            "id": "cyclone_1",
            "lat": 24.8607 + random.uniform(-2, 2), # Coastal area near Karachi
            "lng": 67.0011 + random.uniform(-2, 2),
            "type": "cyclone",
            "wind_speed": random.randint(80, 160),
            "severity": "High",
            "timestamp": datetime.datetime.now().isoformat()
        })
    disasters.extend(cyclones)

    total = len(disasters)

    return {
        "fires": fires,
        "earthquakes": earthquakes,
        "floods": floods,
        "cyclones": cyclones,
        "disasters": disasters,
        "total": total,
        "timestamp": datetime.datetime.now().isoformat(),
        "message": "Satellite data simulated successfully (Mock Module)"
    }

# Test run if file is executed directly
if __name__ == "__main__":
    data = get_satellite_data()
    print(f"✅ Dummy Satellite Data Generated! Total Disasters: {data['total']}")