import pandas as pd
import pytest

from projet_financier.scoring import compute_pd_and_ecl


def test_compute_pd_and_ecl_nominal_and_audit():
    df = pd.DataFrame(
        {
            "dossier_id": ["D1", "D2"],
            "ead": [100_000.0, 80_000.0],
            "lgd": [0.40, 0.50],
            "debt_ratio": [0.20, 0.90],
            "past_due_days": [0, 75],
        }
    )
    scored, meta = compute_pd_and_ecl(df, lgd_shock=0.05)

    assert ((scored["pd"] > 0.0) & (scored["pd"] < 1.0)).all()
    assert (scored["ecl"] >= 0.0).all()
    assert scored.loc[1, "pd"] > scored.loc[0, "pd"]
    assert scored.loc[0, "lgd_effective"] == pytest.approx(0.45)
    assert meta["rows_scored"] == 2
    assert "run_id" in meta and "timestamp_utc" in meta


def test_compute_pd_and_ecl_rejects_missing_column():
    df = pd.DataFrame({"ead": [10_000.0]})
    with pytest.raises(ValueError, match="Colonnes obligatoires manquantes"):
        compute_pd_and_ecl(df)
