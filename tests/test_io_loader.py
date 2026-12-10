from io import BytesIO

import pandas as pd
import pytest

from projet_financier.io_loader import load_uploaded_dataset


class _DummyUpload:
    def __init__(self, name: str, data: bytes) -> None:
        self.name = name
        self._data = data

    def getvalue(self) -> bytes:
        return self._data


def test_load_csv_and_excel():
    df_src = pd.DataFrame(
        {
            "EAD": [100_000.0],
            "LGD": [0.4],
            "DEBT_RATIO": [0.3],
            "PAST_DUE_DAYS": [10],
        }
    )

    csv_bytes = df_src.to_csv(index=False).encode("utf-8")
    loaded_csv = load_uploaded_dataset(_DummyUpload("portefeuille.csv", csv_bytes))
    assert list(loaded_csv.columns) == ["ead", "lgd", "debt_ratio", "past_due_days"]
    assert len(loaded_csv) == 1

    xlsx_buf = BytesIO()
    with pd.ExcelWriter(xlsx_buf, engine="openpyxl") as writer:
        df_src.to_excel(writer, index=False, sheet_name="Credit")
    loaded_xlsx = load_uploaded_dataset(
        _DummyUpload("portefeuille.xlsx", xlsx_buf.getvalue()),
        sheet_name="Credit",
    )
    assert loaded_xlsx.loc[0, "ead"] == pytest.approx(100_000.0)
