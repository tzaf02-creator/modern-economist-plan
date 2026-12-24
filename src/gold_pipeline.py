from pathlib import Path
import pandas as pd
import pandera.pandas as pa

ECB_SILVER = Path("data/silver/ecb_eur_usd_clean.csv")
EUROSTAT_SILVER = Path("data/silver/eurostat_el_hicp_clean.csv")
FRED_SILVER = Path("data/silver/fred_fedfunds_clean.csv")
GOLD_PATH = Path("data/gold/macro_monthly_panel.csv")

# Data Contract για τον τελικό Gold πίνακα
GOLD_SCHEMA = pa.DataFrameSchema(
    {
        "date": pa.Column("datetime64[ns]", nullable=False, unique=True),
        "hicp_yoy_pct": pa.Column(
            float, nullable=False, checks=pa.Check.in_range(-20.0, 50.0)
        ),
        "fed_funds_rate": pa.Column(
            float, nullable=False, checks=pa.Check.in_range(0.0, 25.0)
        ),
        "eur_usd_avg": pa.Column(
            float, nullable=False, checks=pa.Check.in_range(0.5, 2.5)
        ),
    },
    strict=True,
)


def build_gold_panel() -> pd.DataFrame:
    """Ενώνει τα 3 Silver αρχεία σε έναν ενιαίο μηνιαίο Gold πίνακα."""
    ecb = pd.read_csv(ECB_SILVER, parse_dates=["date"])
    eurostat = pd.read_csv(EUROSTAT_SILVER, parse_dates=["date"])
    fred = pd.read_csv(FRED_SILVER, parse_dates=["date"])

    # Μετατροπή ημερήσιας ισοτιμίας ΕΚΤ σε μηνιαίο μέσο όρο (Month Start)
    ecb_monthly = (
        ecb.set_index("date")["eur_usd"]
        .resample("MS")
        .mean()
        .round(4)
        .reset_index()
        .rename(columns={"eur_usd": "eur_usd_avg"})
    )

    # Ένωση (inner join) όλων των πηγών πάνω στην κοινή μηνιαία ημερομηνία
    gold_df = (
        eurostat.merge(fred, on="date", how="inner")
        .merge(ecb_monthly, on="date", how="inner")
        .sort_values("date")
        .reset_index(drop=True)
    )

    validated_df = GOLD_SCHEMA.validate(gold_df)
    print("[Pandera] Gold Data Contract πέρασε επιτυχώς!")

    GOLD_PATH.parent.mkdir(parents=True, exist_ok=True)
    validated_df.to_csv(GOLD_PATH, index=False)

    print(f"[Gold] Αποθηκεύτηκαν {len(validated_df)} κοινές μηνιαίες παρατηρήσεις: {GOLD_PATH}")
    return validated_df


if __name__ == "__main__":
    panel = build_gold_panel()
    print("\nΤελευταίες 6 γραμμές του ενιαίου Gold πίνακα:")
    print(panel.tail(6))
