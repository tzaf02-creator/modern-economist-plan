import json
from pathlib import Path
import pandas as pd
import requests

# 1. Ρυθμίσεις API και διαδρομών (Bronze -> Silver)
URL = "https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A"
PARAMS = {"lastNObservations": 30, "format": "jsondata"}

BRONZE_PATH = Path("data/bronze/ecb_eur_usd_raw.json")
SILVER_PATH = Path("data/silver/ecb_eur_usd_clean.csv")


def extract_to_bronze() -> dict:
    """Τραβάει τα δεδομένα από την ΕΚΤ και αποθηκεύει το ωμό JSON στο Bronze."""
    response = requests.get(URL, params=PARAMS, timeout=(5, 15))
    response.raise_for_status()  # Σταματάει αμέσως αν δεν είναι 200 OK
    payload = response.json()

    BRONZE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(BRONZE_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"[Bronze] Αποθηκεύτηκε το ακατέργαστο JSON: {BRONZE_PATH}")
    return payload


def transform_to_silver(payload: dict) -> pd.DataFrame:
    """Αντιστοιχίζει ημερομηνίες-τιμές και αποθηκεύει καθαρό CSV στο Silver."""
    time_values = payload["structure"]["dimensions"]["observation"][0]["values"]
    observations = payload["dataSets"][0]["series"]["0:0:0:0:0"]["observations"]

    records = [
        {
            "date": time_values[int(idx)]["id"],
            "eur_usd": float(values[0]),
        }
        for idx, values in observations.items()
    ]

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    SILVER_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(SILVER_PATH, index=False)

    print(f"[Silver] Αποθηκεύτηκαν {len(df)} γραμμές: {SILVER_PATH}")
    return df


if __name__ == "__main__":
    raw_data = extract_to_bronze()
    clean_df = transform_to_silver(raw_data)
    print("\nΤελευταίες 5 παρατηρήσεις:")
    print(clean_df.tail())
