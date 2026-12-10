from __future__ import annotations

import json
from io import BytesIO

import numpy as np
import pandas as pd
import streamlit as st

from projet_financier.io_loader import (
    SUPPORTED_EXTENSIONS,
    list_excel_sheets,
    load_uploaded_dataset,
)
from projet_financier.scoring import compute_pd_and_ecl

st.set_page_config(page_title="Démo Risque de Crédit & ECL", layout="wide")
st.title("Démo Risque de Crédit & ECL (Streamlit Cloud + CI)")
st.caption(
    "Validation explicite du calcul, trace d'audit et export CSV / Excel — aucun stockage persistant."
)

st.sidebar.header("Paramètres de simulation")
seed = int(
    st.sidebar.number_input(
        "Graine aléatoire (seed)", min_value=1, max_value=99999, value=42, step=1
    )
)
n_rows = int(
    st.sidebar.slider(
        "Nombre de dossiers simulés", min_value=50, max_value=1000, value=250, step=50
    )
)
lgd_shock = float(
    st.sidebar.slider(
        "Choc LGD", min_value=-0.10, max_value=0.30, value=0.05, step=0.01
    )
)

st.subheader("1. Chargement des données")
source_mode = st.radio(
    "Source des données",
    options=[
        "Jeu synthétique (démo)",
        "Importer un fichier (CSV, Excel, Parquet, JSON)",
    ],
    horizontal=True,
)

raw_df: pd.DataFrame | None = None
source_label = f"synthetic_seed_{seed}_n_{n_rows}"

if source_mode == "Importer un fichier (CSV, Excel, Parquet, JSON)":
    uploaded_file = st.file_uploader(
        "Choisir un fichier (colonnes attendues : ead, lgd, debt_ratio, past_due_days)",
        type=SUPPORTED_EXTENSIONS,
    )
    if uploaded_file is not None:
        ext = uploaded_file.name.rsplit(".", 1)[-1].lower()
        csv_sep = ","
        selected_sheet: str | int = 0

        if ext == "csv":
            csv_sep = st.selectbox("Séparateur CSV", options=[",", ";", "\t"], index=0)
        elif ext in {"xlsx", "xls"}:
            try:
                sheets = list_excel_sheets(uploaded_file.getvalue())
                selected_sheet = st.selectbox("Feuille Excel", options=sheets, index=0)
            except (ValueError, KeyError, OSError) as exc:
                st.error(f"Impossible de lire les feuilles Excel : {exc}")
                st.stop()

        try:
            raw_df = load_uploaded_dataset(
                uploaded_file,
                sheet_name=selected_sheet,
                csv_sep=csv_sep,
            )
            source_label = (
                f"{uploaded_file.name} (feuille: {selected_sheet})"
                if ext in {"xlsx", "xls"}
                else uploaded_file.name
            )
            st.success(
                f"Fichier chargé : {uploaded_file.name} ({len(raw_df)} lignes, {len(raw_df.columns)} colonnes)"
            )
        except (ValueError, KeyError, OSError) as exc:
            st.error(f"Erreur lors du chargement du fichier : {exc}")
            st.stop()
    else:
        st.info("Veuillez sélectionner un fichier ou repasser sur le jeu synthétique.")
        st.stop()
else:
    rng = np.random.default_rng(seed)
    raw_df = pd.DataFrame(
        {
            "dossier_id": [f"DOS-{i:04d}" for i in range(1, n_rows + 1)],
            "ead": rng.uniform(10_000.0, 250_000.0, size=n_rows),
            "lgd": rng.uniform(0.25, 0.65, size=n_rows),
            "debt_ratio": rng.uniform(0.10, 0.95, size=n_rows),
            "past_due_days": rng.integers(0, 120, size=n_rows),
        }
    )

st.subheader("2. Validation et exécution du calcul")
current_config_key = (
    f"{source_label}|seed={seed}|n={n_rows}|shock={lgd_shock}|rows={len(raw_df)}"
)

if "validated_result" not in st.session_state:
    st.session_state["validated_result"] = None

validated_state = st.session_state["validated_result"]
is_up_to_date = (
    validated_state is not None
    and validated_state.get("config_key") == current_config_key
)

col_btn, col_status = st.columns([1, 3])
with col_btn:
    validate_clicked = st.button(
        "Valider et lancer le calcul", type="primary", use_container_width=True
    )

with col_status:
    if is_up_to_date:
        st.success(f"Calcul validé — Run ID : `{validated_state['meta']['run_id']}`")
    elif validated_state is not None:
        st.warning(
            "Les paramètres ou données ont changé depuis la dernière validation. Cliquez sur **Valider et lancer le calcul**."
        )
    else:
        st.info(
            "En attente de validation : cliquez sur **Valider et lancer le calcul** pour exécuter et auditer le scoring."
        )

if validate_clicked:
    try:
        scored_df, audit_meta = compute_pd_and_ecl(raw_df, lgd_shock=lgd_shock)
        audit_meta["source"] = source_label
        audit_meta["seed"] = seed if source_mode == "Jeu synthétique (démo)" else None
        st.session_state["validated_result"] = {
            "config_key": current_config_key,
            "df": scored_df,
            "meta": audit_meta,
        }
        validated_state = st.session_state["validated_result"]
        st.rerun()
    except ValueError as exc:
        st.error(f"Erreur de validation des données : {exc}")
        st.stop()

if validated_state is None:
    st.stop()

scored_df = validated_state["df"]
audit_meta = validated_state["meta"]

st.subheader("3. Indicateurs de risque")
col1, col2, col3 = st.columns(3)
col1.metric("EAD Totale", f"{audit_meta['total_ead']:,.2f}")
col2.metric("ECL Totale", f"{audit_meta['total_ecl']:,.2f}")
col3.metric("PD Moyenne", f"{scored_df['pd'].mean() * 100:.2f}%")

with st.expander("Trace d'audit de l'exécution validée"):
    st.json(audit_meta)

st.subheader("4. Répartition par classe de risque")
st.bar_chart(scored_df["risk_bucket"].value_counts())

st.subheader("5. Dossiers scorés et export")
st.dataframe(scored_df.head(25), use_container_width=True)

csv_bytes = scored_df.to_csv(index=False).encode("utf-8")

excel_buf = BytesIO()
with pd.ExcelWriter(excel_buf, engine="openpyxl") as writer:
    scored_df.to_excel(writer, index=False, sheet_name="Resultats_ECL")
    pd.DataFrame([audit_meta]).to_excel(writer, index=False, sheet_name="Audit_Run")
excel_bytes = excel_buf.getvalue()

dl_col1, dl_col2, dl_col3 = st.columns(3)
with dl_col1:
    st.download_button(
        label="Télécharger CSV",
        data=csv_bytes,
        file_name=f"scoring_ecl_{audit_meta['run_id']}.csv",
        mime="text/csv",
        use_container_width=True,
    )
with dl_col2:
    st.download_button(
        label="Télécharger Excel (.xlsx)",
        data=excel_bytes,
        file_name=f"scoring_ecl_{audit_meta['run_id']}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
with dl_col3:
    st.download_button(
        label="Télécharger trace d'audit (.json)",
        data=json.dumps(audit_meta, indent=2, ensure_ascii=False).encode("utf-8"),
        file_name=f"audit_{audit_meta['run_id']}.json",
        mime="application/json",
        use_container_width=True,
    )
