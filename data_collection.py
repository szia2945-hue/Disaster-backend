import os
import requests
from pymongo import MongoClient
from dotenv import load_dotenv
from datetime import datetime, UTC
from sensor_data import analyze_weather_for_storm   # new import

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
API_KEY = os.getenv("OPENWEATHER_API_KEY")
CITY = "Rawalpindi"
LAT = 33.6007          # Rawalpindi coordinates
LNG = 73.0679

client = MongoClient(MONGO_URI)
db = client["disaster_response"]
collection = db["weather_data"]

url = f"https://api.openweathermap.org/data/2.5/weather?q={CITY}&appid={API_KEY}&units=metric"
response = requests.get(url)

if response.status_code == 200:
    data = response.json()
    storm = analyze_weather_for_storm(data)       # new line
    print("Storm analysis:", storm)               # new line
    storm_analysis = analyze_weather_for_storm(data)
    weather = {
        "city": CITY,
        "temperature": data["main"]["temp"],
        "humidity": data["main"]["humidity"],
        "condition": data["weather"][0]["description"],
        "wind_speed": data["wind"]["speed"],
        "storm_risk": storm_analysis,
        "lat": LAT,          # new
        "lng": LNG,          # new
        "timestamp": datetime.now(UTC)
    }
    collection.insert_one(weather)
    print("Weather data inserted:", weather)
else:
    print("Error fetching weather:", response.status_code, response.text)