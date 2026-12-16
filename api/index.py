import os
import json
import re
import urllib.request
import urllib.error
from flask import Flask, request, jsonify

app = Flask(__name__)

API_URL = "https://api.football-data.org/v4"

@app.route("/api", methods=["GET"])
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "ok",
        "message": "MeczLab API działa",
        "version": "1.0"
    })


@app.route("/matches", methods=["GET"])
def matches():
    return football_data("matches")


@app.route("/competitions", methods=["GET"])
def competitions():
    return football_data("competitions")


@app.route("/standings", methods=["GET"])
def standings():
    code = request.args.get("competition", "PL")
    if not re.fullmatch(r"[A-Z0-9]{2,5}", code):
        return jsonify({"error": "Nieprawidłowy kod ligi"}), 400
    return football_data(f"competitions/{code}/standings")


@app.route("/scorers", methods=["GET"])
def scorers():
    code = request.args.get("competition", "PL")
    if not re.fullmatch(r"[A-Z0-9]{2,5}", code):
        return jsonify({"error": "Nieprawidłowy kod ligi"}), 400
    return football_data(f"competitions/{code}/scorers")


def football_data(endpoint):
    token = os.environ.get("FOOTBALL_DATA_TOKEN")

    if not token:
        return jsonify({
            "error": "Brak konfiguracji tokenu API"
        }), 500

    allowed = {
        "matches",
        "competitions",
    }

    if endpoint not in allowed and not re.fullmatch(
        r"competitions/[A-Z0-9]{2,5}/(standings|scorers)",
        endpoint
    ):
        return jsonify({"error": "Niedozwolony endpoint"}), 400

    params = {}

    for key in ("dateFrom", "dateTo", "status", "matchday", "limit"):
        value = request.args.get(key)
        if value:
            params[key] = value

    if "status" in params and params["status"] not in {
        "SCHEDULED", "LIVE", "IN_PLAY", "PAUSED", "FINISHED"
    }:
        return jsonify({"error": "Nieprawidłowy status"}), 400

    if "limit" in params:
        try:
            params["limit"] = str(max(1, min(100, int(params["limit"]))))
        except ValueError:
            return jsonify({"error": "Nieprawidłowy limit"}), 400

    url = f"{API_URL}/{endpoint}"

    if params:
        from urllib.parse import urlencode
        url += "?" + urlencode(params)

    req = urllib.request.Request(
        url,
        headers={
            "X-Auth-Token": token,
            "User-Agent": "MeczLab/1.0"
        }
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))
            return jsonify(data)

    except urllib.error.HTTPError as error:
        try:
            details = error.read().decode("utf-8")
        except Exception:
            details = "Błąd zewnętrznego API"

        return jsonify({
            "error": "Football-Data API zwróciło błąd",
            "status": error.code,
            "details": details
        }), error.code

    except Exception:
        return jsonify({
            "error": "Nie udało się połączyć z Football-Data API"
        }), 502
