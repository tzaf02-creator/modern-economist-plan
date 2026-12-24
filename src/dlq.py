from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import pandera.pandas as pa


def validate_with_dlq(
    df: pd.DataFrame,
    schema: pa.DataFrameSchema,
    dlq_path: Path,
) -> pd.DataFrame:
    """Ελέγχει το DataFrame με Pandera (lazy=True).
    Οι προβληματικές γραμμές απομονώνονται στο dlq_path (Quarantine)
    και επιστρέφονται μόνο οι έγκυρες γραμμές για το Silver layer.
    """
    try:
        validated_df = schema.validate(df, lazy=True)
        print("[Pandera] Data Contract πέρασε 100% (0 γραμμές στο DLQ).")
        return validated_df
    except pa.errors.SchemaErrors as err:
        failure_cases = err.failure_cases
        row_errors = failure_cases.dropna(subset=["index"])
        bad_indices = [i for i in row_errors["index"].unique() if i in df.index]

        # Αν το σφάλμα είναι δομικό (π.χ. λείπει στήλη), σταματάμε κανονικά
        if not bad_indices:
            raise err

        # Καταγραφή αιτίας απόρριψης ανά γραμμή
        reasons = (
            row_errors.groupby("index")["check"]
            .apply(lambda s: "; ".join(s.astype(str).unique()))
        )

        bad_rows = df.loc[bad_indices].copy()
        bad_rows["rejection_reason"] = bad_rows.index.map(reasons)
        bad_rows["quarantined_at"] = datetime.now(timezone.utc).isoformat()

        dlq_path.parent.mkdir(parents=True, exist_ok=True)
        bad_rows.to_csv(dlq_path, index=False)
        print(f"[DLQ] Απομονώθηκαν {len(bad_rows)} προβληματικές γραμμές στο: {dlq_path}")

        # Κρατάμε μόνο τις καθαρές γραμμές και επιβεβαιώνουμε ότι περνούν το schema
        clean_df = df.drop(index=bad_indices).reset_index(drop=True)
        return schema.validate(clean_df)
