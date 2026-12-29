from pathlib import Path
from typing import Literal
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

SEUIL = 0.30
MODEL_PATH = Path(__file__).resolve().parent.parent / "modele.joblib"

app = FastAPI(
    title="API Scoring Crédit",
    description="Prédiction de la probabilité de défaut crédit (seuil 0.30) à partir de modele.joblib.",
    version="1.0.0",
)

model = None


@app.on_event("startup")
def load_model():
    global model
    if not MODEL_PATH.exists():
        raise RuntimeError(f"Modèle introuvable : {MODEL_PATH}")
    model = joblib.load(MODEL_PATH)


class DemandeCredit(BaseModel):
    person_age: int = Field(..., ge=18, le=100, description="Âge de l'emprunteur")
    person_income: float = Field(..., ge=0.0, description="Revenu annuel")
    person_emp_length: float = Field(..., ge=0.0, le=60.0, description="Ancienneté d'emploi (années)")
    loan_amnt: float = Field(..., ge=0.0, description="Montant du prêt")
    loan_int_rate: float = Field(..., ge=0.0, le=50.0, description="Taux d'intérêt (%)")
    loan_percent_income: float = Field(..., ge=0.0, le=2.0, description="Ratio montant du prêt / revenu")
    cb_person_cred_hist_length: int = Field(..., ge=0, le=50, description="Durée historique crédit (années)")
    person_home_ownership: Literal["RENT", "MORTGAGE", "OWN", "OTHER"]
    loan_intent: Literal[
        "PERSONAL",
        "EDUCATION",
        "MEDICAL",
        "VENTURE",
        "HOMEIMPROVEMENT",
        "DEBTCONSOLIDATION",
    ]
    loan_grade: Literal["A", "B", "C", "D", "E", "F", "G"]
    cb_person_default_on_file: Literal["N", "Y"]


class ReponsePrediction(BaseModel):
    probabilite_defaut: float
    seuil: float
    prediction: int
    decision: str


def _encoder_features(demande: DemandeCredit) -> pd.DataFrame:
    row = {
        "person_age": demande.person_age,
        "person_income": demande.person_income,
        "person_emp_length": demande.person_emp_length,
        "loan_amnt": demande.loan_amnt,
        "loan_int_rate": demande.loan_int_rate,
        "loan_percent_income": demande.loan_percent_income,
        "cb_person_cred_hist_length": demande.cb_person_cred_hist_length,
        "person_home_ownership_MORTGAGE": int(demande.person_home_ownership == "MORTGAGE"),
        "person_home_ownership_OTHER": int(demande.person_home_ownership == "OTHER"),
        "person_home_ownership_OWN": int(demande.person_home_ownership == "OWN"),
        "person_home_ownership_RENT": int(demande.person_home_ownership == "RENT"),
        "loan_intent_DEBTCONSOLIDATION": int(demande.loan_intent == "DEBTCONSOLIDATION"),
        "loan_intent_EDUCATION": int(demande.loan_intent == "EDUCATION"),
        "loan_intent_HOMEIMPROVEMENT": int(demande.loan_intent == "HOMEIMPROVEMENT"),
        "loan_intent_MEDICAL": int(demande.loan_intent == "MEDICAL"),
        "loan_intent_PERSONAL": int(demande.loan_intent == "PERSONAL"),
        "loan_intent_VENTURE": int(demande.loan_intent == "VENTURE"),
        "loan_grade_A": int(demande.loan_grade == "A"),
        "loan_grade_B": int(demande.loan_grade == "B"),
        "loan_grade_C": int(demande.loan_grade == "C"),
        "loan_grade_D": int(demande.loan_grade == "D"),
        "loan_grade_E": int(demande.loan_grade == "E"),
        "loan_grade_F": int(demande.loan_grade == "F"),
        "loan_grade_G": int(demande.loan_grade == "G"),
        "cb_person_default_on_file_N": int(demande.cb_person_default_on_file == "N"),
        "cb_person_default_on_file_Y": int(demande.cb_person_default_on_file == "Y"),
    }
    cols = list(getattr(model, "feature_names_in_", row.keys()))
    return pd.DataFrame([row])[cols]


@app.get("/health")
def health():
    return {
        "status": "ok",
        "model_loaded": model is not None,
        "seuil": SEUIL,
    }


@app.post("/predict", response_model=ReponsePrediction)
def predict(demande: DemandeCredit):
    if model is None:
        raise HTTPException(status_code=503, detail="Modèle non chargé")
    df = _encoder_features(demande)
    proba = float(model.predict_proba(df)[:, 1][0])
    pred = int(proba >= SEUIL)
    decision = "Risque élevé (1)" if pred == 1 else "Risque faible/modéré (0)"
    return ReponsePrediction(
        probabilite_defaut=round(proba, 6),
        seuil=SEUIL,
        prediction=pred,
        decision=decision,
    )
