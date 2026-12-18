"""Independent document reader checks; no comparison against raw PDF bytes."""
import os
from pathlib import Path
from pypdf import PdfReader
from openpyxl import load_workbook
out = Path(os.environ["RUNNER_TEMP"]) / "carrieres-rust-recette"
for i in range(2):
    f = out / f"test-{i}.pdf"
    pdf = PdfReader(f)
    assert not pdf.get_fields()
    text = "\n".join(p.extract_text() for p in pdf.pages)
    assert "Élodie Exemple" in text
    assert "Bases légales" in text and "01/08/2026" in text
    assert any(p.get("/Annots") for p in pdf.pages)
    wb = load_workbook(out/f"test-{i}.xlsx")
    assert len(wb.worksheets)==2 and wb.worksheets[1].title=="Conditions"
    assert any(c.value=="Élodie Exemple" for row in wb.worksheets[0] for c in row)
    assert any(getattr(c, "hyperlink", None) for row in wb.worksheets[1] for c in row)
    assert any(getattr(c, "is_date", False) for row in wb.worksheets[0] for c in row)
    print(f"PDF et XLSX {i}: contenu, liens et dates vérifiés.")
