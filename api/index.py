"MeczLab/1.0"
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
