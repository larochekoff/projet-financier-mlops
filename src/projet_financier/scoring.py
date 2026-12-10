from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import numpy as np
import pandas as pd


def compute_pd_and_ecl(
    df: pd.DataFrame,
    ead_col: str = "ead",
    lgd_col: str = "lgd",
    debt_ratio_col: str = "debt_ratio",
    past_due_days_col: str = "past_due_days",
    lgd_shock: float = 0.0,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """Calcule PD, ECL et bucket de risque de manière déterministe et auditable."""
    if df.empty:
        raise ValueError("Le jeu de données d'entrée est vide.")

    required = {ead_col, lgd_col, debt_ratio_col, past_due_days_col}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Colonnes obligatoires manquantes : {sorted(missing)}")

    if not (-0.5 <= lgd_shock <= 0.5):
        raise ValueError("lgd_shock doit être compris entre -0.5 et 0.5.")

    out = df.copy()
    ead = pd.to_numeric(out[ead_col], errors="coerce").clip(lower=0.0)
    lgd_base = pd.to_numeric(out[lgd_col], errors="coerce").clip(0.0, 1.0)
    lgd = (lgd_base + lgd_shock).clip(0.0, 1.0)
    debt_ratio = pd.to_numeric(out[debt_ratio_col], errors="coerce").clip(0.0, 2.0)
    past_due_days = pd.to_numeric(out[past_due_days_col], errors="coerce").clip(
        0.0, 365.0
    )

    if (
        ead.isna().any()
        or lgd_base.isna().any()
        or debt_ratio.isna().any()
        or past_due_days.isna().any()
    ):
        raise ValueError(
            "Des valeurs non numériques ou manquantes ont été détectées dans les colonnes d'entrée."
        )

    logit = -2.2 + 2.4 * debt_ratio + 0.03 * past_due_days
    pd_values = np.clip(1.0 / (1.0 + np.exp(-logit)), 0.0001, 0.9999)

    out["ead_clean"] = ead
    out["lgd_effective"] = lgd
    out["pd"] = pd_values
    out["ecl"] = out["pd"] * out["lgd_effective"] * out["ead_clean"]
    out["risk_bucket"] = pd.cut(
        out["pd"],
        bins=[-0.01, 0.05, 0.15, 1.01],
        labels=["Faible (Stage 1)", "Modéré (Stage 2)", "Élevé (Stage 3)"],
    )

    audit_meta: dict[str, object] = {
        "run_id": str(uuid4())[:8],
        "timestamp_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "rows_scored": len(out),
        "lgd_shock": float(lgd_shock),
        "total_ead": round(float(out["ead_clean"].sum()), 2),
        "total_ecl": round(float(out["ecl"].sum()), 2),
    }
    return out, audit_meta
