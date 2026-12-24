import json
from pathlib import Path
import pandas as pd
import pandera.pandas as pa
import requests

# 1. Ρυθμίσεις Eurostat API (Ετήσιος πληθωρισμός HICP Ελλάδας)
URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_minr"
PARAMS = {
    "lang": "EN",
    "freq": "M",
    "unit": "RCH_A",
    "coicop18": "TOTAL",
    "geo": "EL",
    "sinceTimePeriod": "2024-01",
}

BRONZE_PATH = Path("data/bronze/eurostat_el_hicp_raw.json")
SILVER_PATH = Path("data/silver/eurostat_el_hicp_clean.csv")

# 2. Data Contract για το Silver layer
SILVER_SCHEMA = pa.DataFrameSchema(
    {
        "date": pa.Column("datetime64[ns]", nullable=False, unique=True),
        "hicp_yoy_pct": pa.Column(
            float,
            nullable=False,
            checks=pa.Check.in_range(-20.0, 50.0),
        ),
    },
    strict=True,
)


def extract_to_bronze() -> dict:
    """Τραβάει το JSON-stat από τη Eurostat και το αποθηκεύει στο Bronze."""
    response = requests.get(URL, params=PARAMS, timeout=(5, 20))
    response.raise_for_status()
    payload = response.json()

    BRONZE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(BRONZE_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"[Bronze] Αποθηκεύτηκε το ακατέργαστο JSON: {BRONZE_PATH}")
    return payload


def transform_and_validate(payload: dict) -> pd.DataFrame:
    """Εξάγει μήνες & τιμές πληθωρισμού, ελέγχει με Pandera και αποθηκεύει στο Silver."""
    time_index = payload["dimension"]["time"]["category"]["index"]
    values = payload["value"]

    records = []
    for period, idx in time_index.items():
        raw_val = values.get(str(idx)) if isinstance(values, dict) else values[idx]
        if raw_val is not None:
            records.append({"date": period, "hicp_yoy_pct": float(raw_val)})

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"], format="%Y-%m")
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
    print("\nΤελευταίες 5 μηνιαίες παρατηρήσεις πληθωρισμού Ελλάδας (%):")
    print(clean_df.tail())
