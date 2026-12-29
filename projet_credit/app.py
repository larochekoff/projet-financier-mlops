from pathlib import Path
import joblib
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Scoring Crédit", layout="centered")
st.title("Simulation de Risque Crédit")

SEUIL = 0.30
MODEL_PATH = Path(__file__).resolve().parent / "modele.joblib"

@st.cache_resource
def load_model(path: Path):
    return joblib.load(path)

model = load_model(MODEL_PATH)
st.write(f"**Seuil de décision :** {SEUIL:.0%}")

person_age = st.number_input("Âge (`person_age`)", min_value=18, max_value=100, value=30, step=1)
person_income = st.number_input("Revenu annuel (`person_income`)", min_value=0.0, value=50000.0, step=1000.0)
person_emp_length = st.number_input("Ancienneté emploi en années (`person_emp_length`)", min_value=0.0, max_value=60.0, value=5.0, step=0.5)
loan_amnt = st.number_input("Montant du prêt (`loan_amnt`)", min_value=0.0, value=10000.0, step=500.0)
loan_int_rate = st.number_input("Taux d'intérêt % (`loan_int_rate`)", min_value=0.0, max_value=50.0, value=11.0, step=0.1)
loan_percent_income = st.number_input("Part du prêt / revenu (`loan_percent_income`)", min_value=0.0, max_value=2.0, value=0.20, step=0.01)
cb_person_cred_hist_length = st.number_input("Historique crédit en années (`cb_person_cred_hist_length`)", min_value=0, max_value=50, value=4, step=1)

home_ownership = st.selectbox("Logement", ["RENT", "MORTGAGE", "OWN", "OTHER"])
loan_intent = st.selectbox("Objet du prêt", ["PERSONAL", "EDUCATION", "MEDICAL", "VENTURE", "HOMEIMPROVEMENT", "DEBTCONSOLIDATION"])
loan_grade = st.selectbox("Note crédit (`loan_grade`)", ["A", "B", "C", "D", "E", "F", "G"])
default_on_file = st.selectbox("Historique de défaut (`cb_person_default_on_file`)", ["N", "Y"])

if st.button("Prédire"):
    row = {
        "person_age": person_age,
        "person_income": person_income,
        "person_emp_length": person_emp_length,
        "loan_amnt": loan_amnt,
        "loan_int_rate": loan_int_rate,
        "loan_percent_income": loan_percent_income,
        "cb_person_cred_hist_length": cb_person_cred_hist_length,
        "person_home_ownership_MORTGAGE": int(home_ownership == "MORTGAGE"),
        "person_home_ownership_OTHER": int(home_ownership == "OTHER"),
        "person_home_ownership_OWN": int(home_ownership == "OWN"),
        "person_home_ownership_RENT": int(home_ownership == "RENT"),
        "loan_intent_DEBTCONSOLIDATION": int(loan_intent == "DEBTCONSOLIDATION"),
        "loan_intent_EDUCATION": int(loan_intent == "EDUCATION"),
        "loan_intent_HOMEIMPROVEMENT": int(loan_intent == "HOMEIMPROVEMENT"),
        "loan_intent_MEDICAL": int(loan_intent == "MEDICAL"),
        "loan_intent_PERSONAL": int(loan_intent == "PERSONAL"),
        "loan_intent_VENTURE": int(loan_intent == "VENTURE"),
        "loan_grade_A": int(loan_grade == "A"),
        "loan_grade_B": int(loan_grade == "B"),
        "loan_grade_C": int(loan_grade == "C"),
        "loan_grade_D": int(loan_grade == "D"),
        "loan_grade_E": int(loan_grade == "E"),
        "loan_grade_F": int(loan_grade == "F"),
        "loan_grade_G": int(loan_grade == "G"),
        "cb_person_default_on_file_N": int(default_on_file == "N"),
        "cb_person_default_on_file_Y": int(default_on_file == "Y"),
    }
    cols = list(getattr(model, "feature_names_in_", row.keys()))
    df = pd.DataFrame([row])[cols]

    proba = float(model.predict_proba(df)[:, 1][0])
    pred = int(proba >= SEUIL)
    st.metric("Probabilité de défaut", f"{proba:.2%}")
    if pred == 1:
        st.write("**Décision :** Risque élevé (1)")
    else:
        st.write("**Décision :** Risque faible/modéré (0)")
