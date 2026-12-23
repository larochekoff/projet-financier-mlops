def run_scoring_check(payload: dict | None = None) -> dict:
    data = payload or {}
    return {"status": "ready", "records_count": len(data.get("records", []))}
