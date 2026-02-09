
#ml_trend.py 


def ml_trend(model, X):
    """
    X must be pandas DataFrame with exact feature names
    """

    proba = model.predict_proba(X)[0]

    down = float(proba[0])
    up = float(proba[1])

    if up > 0.55:
        direction = "UP"
    elif down > 0.55:
        direction = "DOWN"
    else:
        direction = "NEUTRAL"

    return {
        "up_prob": up,
        "down_prob": down,
        "direction": direction
    }
