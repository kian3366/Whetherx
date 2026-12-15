from flask import Flask, render_template, request, jsonify
import requests

app = Flask(__name__)
BASE = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST = "https://api.open-meteo.com/v1/forecast"

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/weather")
def weather():
    city = request.args.get("city", "Tehran").strip()
    if not city:
        return jsonify({"error": "نام شهر را وارد کن."}), 400

    try:
        geo = requests.get(
            BASE,
            params={"name": city, "count": 10, "language": "fa", "format": "json"},
            timeout=15
        )
        geo.raise_for_status()
        results = geo.json().get("results", [])

        # Only accept locations in Iran.
        iran_places = [p for p in results if p.get("country_code", "").lower() == "ir"]
        if not iran_places:
            return jsonify({"error": "این شهر در ایران پیدا نشد. نام شهر را دوباره بررسی کن."}), 404

        place = iran_places[0]
        lat, lon = place["latitude"], place["longitude"]

        forecast = requests.get(
            FORECAST,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,weather_code,wind_speed_10m",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                "timezone": "auto",
                "forecast_days": 7
            },
            timeout=15
        )
        forecast.raise_for_status()
        data = forecast.json()
        return jsonify({
            "city": place.get("name", city),
            "province": place.get("admin1", ""),
            "country": "ایران",
            "current": data.get("current", {}),
            "daily": data.get("daily", {})
        })
    except requests.RequestException:
        return jsonify({"error": "اتصال به سرویس هواشناسی برقرار نشد. اینترنت را بررسی کن و دوباره تلاش کن."}), 502
    except (KeyError, ValueError):
        return jsonify({"error": "اطلاعات هواشناسی کامل دریافت نشد. دوباره تلاش کن."}), 502

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
