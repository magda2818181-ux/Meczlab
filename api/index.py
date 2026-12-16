
import os
import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

API_URL = "https://api.football-data.org/v4"


def football_data(path, params=None):
    token = os.environ.get("FOOTBALL_DATA_TOKEN")
    if not token:
        return None, "Brak tokenu FOOTBALL_DATA_TOKEN w Vercel."

    try:
        response = requests.get(
            f"{API_URL}/{path.lstrip('/')}",
            headers={"X-Auth-Token": token},
            params=params,
            timeout=20
        )

        if response.status_code == 401:
            return None, "Nieprawidłowy token API."
        if response.status_code == 403:
            return None, "Brak dostępu do tych danych w Twoim planie API."
        if response.status_code == 429:
            return None, "Przekroczono limit zapytań API."

        response.raise_for_status()
        return response.json(), None

    except requests.RequestException:
        return None, "Nie udało się połączyć z serwerem danych meczowych."


@app.route("/", methods=["GET"])
@app.route("/api", methods=["GET"])
def home():
    return jsonify({
        "status": "ok",
        "message": "MeczLab działa"
    })


@app.route("/competitions", methods=["GET"])
def competitions():
    data, error = football_data("competitions")
    if error:
        return jsonify({"error": error}), 500

    items = [
        {
            "id": item.get("id"),
            "name": item.get("name"),
            "code": item.get("code"),
            "area": item.get("area", {}).get("name", "")
        }
        for item in data.get("competitions", [])
        if item.get("code")
    ]

    return jsonify({"competitions": items})


@app.route("/teams", methods=["GET"])
def teams():
    code = request.args.get("competition", "").strip().upper()

    if not code:
        return jsonify({"error": "Wybierz ligę."}), 400

    data, error = football_data(f"competitions/{code}/teams")
    if error:
        return jsonify({"error": error}), 500

    items = [
        {
            "id": team.get("id"),
            "name": team.get("name"),
            "shortName": team.get("shortName"),
            "crest": team.get("crest")
        }
        for team in data.get("teams", [])
    ]

    return jsonify({"teams": items})


def get_team_form(team_id):
    data, error = football_data(
        f"teams/{team_id}/matches",
        {"status": "FINISHED", "limit": 5}
    )

    if error:
        return None, error

    matches = data.get("matches", [])
    form = []
    wins = draws = losses = goals_for = goals_against = 0

    for match in matches:
        home = match.get("homeTeam", {})
        away = match.get("awayTeam", {})
        score = match.get("score", {}).get("fullTime", {})

        if score.get("home") is None or score.get("away") is None:
            continue

        is_home = home.get("id") == int(team_id)
        scored = score["home"] if is_home else score["away"]
        conceded = score["away"] if is_home else score["home"]

        goals_for += scored
        goals_against += conceded

        if scored > conceded:
            result = "W"
            wins += 1
        elif scored == conceded:
            result = "D"
            draws += 1
        else:
            result = "L"
            losses += 1

        form.append({
            "result": result,
            "opponent": away.get("name") if is_home else home.get("name"),
            "goalsFor": scored,
            "goalsAgainst": conceded,
            "date": match.get("utcDate", "")[:10]
        })

    return {
        "form": form,
        "played": len(form),
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "goalsFor": goals_for,
        "goalsAgainst": goals_against
    }, None


@app.route("/analyze", methods=["GET"])
def analyze():
    home_id = request.args.get("home", "").strip()
    away_id = request.args.get("away", "").strip()

    if not home_id.isdigit() or not away_id.isdigit():
        return jsonify({"error": "Wybierz obie drużyny."}), 400

    if home_id == away_id:
        return jsonify({"error": "Wybierz dwie różne drużyny."}), 400

    home_data, error = get_team_form(home_id)
    if error:
        return jsonify({"error": error}), 500

    away_data, error = get_team_form(away_id)
    if error:
        return jsonify({"error": error}), 500

    home_points = home_data["wins"] * 3 + home_data["draws"]
    away_points = away_data["wins"] * 3 + away_data["draws"]

    return jsonify({
        "home": home_data,
        "away": away_data,
        "comparison": {
            "homePoints": home_points,
            "awayPoints": away_points,
            "homeGoals": home_data["goalsFor"],
            "awayGoals": away_data["goalsFor"]
        },
        "note": "To porównanie ostatnich dostępnych wyników, a nie pewna prognoza rezultatu."
    })


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Nie znaleziono adresu API."}), 404


if __name__ == "__main__":
    app.run()
