import json
import os
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd
import pandera.pandas as pa
import requests

# Φόρτωση μεταβλητών περιβάλλοντος από το τοπικό .env
load_dotenv()

API_KEY = os.getenv("FRED_API_KEY")
if not API_KEY:
    raise ValueError("Λείπει το FRED_API_KEY από το αρχείο .env!")

URL = "https://api.stlouisfed.org/fred/series/observations"
PARAMS = {
    "series_id": "FEDFUNDS",
    "api_key": API_KEY,
    "file_type": "json",
    "observation_start": "2024-01-01",
}

BRONZE_PATH = Path("data/bronze/fred_fedfunds_raw.json")
SILVER_PATH = Path("data/silver/fred_fedfunds_clean.csv")

SILVER_SCHEMA = pa.DataFrameSchema(
    {
        "date": pa.Column("datetime64[ns]", nullable=False, unique=True),
        "fed_funds_rate": pa.Column(
            float,
            nullable=False,
            checks=pa.Check.in_range(0.0, 25.0),
        ),
    },
    strict=True,
)


def extract_to_bronze() -> dict:
    """Τραβάει το FEDFUNDS από το FRED API και αποθηκεύει το ωμό JSON στο Bronze."""
    response = requests.get(URL, params=PARAMS, timeout=(5, 15))
    response.raise_for_status()
    payload = response.json()

    BRONZE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(BRONZE_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"[Bronze] Αποθηκεύτηκε το ακατέργαστο JSON: {BRONZE_PATH}")
    return payload


def transform_and_validate(payload: dict) -> pd.DataFrame:
    """Καθαρίζει τις παρατηρήσεις, ελέγχει με Pandera και αποθηκεύει στο Silver."""
    records = [
        {"date": obs["date"], "fed_funds_rate": float(obs["value"])}
        for obs in payload["observations"]
        if obs["value"] != "."
    ]

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    validated_df = SILVER_SCHEMA.validate(df)
    print("[Pandera] Data Contract πέρασε επιτυχώς!")

    SILVER_PATH.parent.mkdir(parents=True, exist_ok=True)
    validated_df.to_csv(SILVER_PATH, index=False)

    print(f"[Silver] Αποθηκεύτηκαν {len(validated_df)} μηνιαίες παρατηρήσεις: {SILVER_PATH}")
    return validated_df


if __name__ == "__main__":
    raw_data = extract_to_bronze()
    clean_df = transform_and_validate(raw_data)
    print("\nΤελευταίες 5 μηνιαίες παρατηρήσεις επιτοκίου Fed (%):")
    print(clean_df.tail())
