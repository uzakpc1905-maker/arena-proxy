import os
import time
from datetime import datetime
from flask import Flask, jsonify, request
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app)

# Render Environment Variables'tan alır, yoksa varsayılanı kullanır
API_FOOTBALL_KEY = os.environ.get("API_FOOTBALL_KEY", "5d6d1a9c619ff6227b6c0098a58b2aed")
LEAGUE_ID = 203  # Trendyol Süper Lig

CACHE = {}
CACHE_TTL = 600  # 10 dakika önbellek

def get_current_season():
    now = datetime.now()
    return now.year if now.month >= 7 else now.year - 1

def fetch_cached(url, headers=None, params=None):
    cache_key = f"{url}:{params}"
    now = time.time()
    if cache_key in CACHE and (now - CACHE[cache_key]["time"] < CACHE_TTL):
        return CACHE[cache_key]["data"]

    resp = requests.get(url, headers=headers, params=params, timeout=15)
    data = resp.json()
    if resp.status_code == 200:
        CACHE[cache_key] = {"time": now, "data": data}
    return data

@app.route("/")
def home():
    return jsonify({"status": "ok", "season": get_current_season(), "league": "Trendyol Süper Lig"})

@app.route("/api/standings")
def standings():
    season = get_current_season()
    data = fetch_cached(
        "https://v3.football.api-sports.io/standings",
        headers={"x-apisports-key": API_FOOTBALL_KEY},
        params={"league": LEAGUE_ID, "season": season},
    )
    return jsonify(data)

@app.route("/api/fixtures")
def fixtures():
    season = get_current_season()
    date = request.args.get("date")
    params = {"league": LEAGUE_ID, "season": season}
    if date:
        params["date"] = date
    data = fetch_cached(
        "https://v3.football.api-sports.io/fixtures",
        headers={"x-apisports-key": API_FOOTBALL_KEY},
        params=params,
    )
    return jsonify(data)

@app.route("/api/fixture/<int:fixture_id>/<string:kind>")
def fixture_detail(fixture_id, kind):
    endpoint = f"https://v3.football.api-sports.io/fixtures/{kind}"
    if kind == "odds":
        endpoint = "https://v3.football.api-sports.io/odds"
    data = fetch_cached(
        endpoint,
        headers={"x-apisports-key": API_FOOTBALL_KEY},
        params={"fixture": fixture_id},
    )
    return jsonify(data)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
