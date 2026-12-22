"""Check the exported PDF layout and links with an independent reader."""
import os
from pathlib import Path

from pypdf import PdfReader

out = Path(os.environ["RUNNER_TEMP"]) / "carrieres-rust-recette"
assert not list(out.glob("*.xlsx"))
for i in range(2):
    pdf = PdfReader(out / f"test-{i}.pdf")
    assert not pdf.get_fields()
    pages = [p.extract_text().strip() for p in pdf.pages]
    assert "Élodie Exemple" in pages[0] and "01/08/2026" in pages[0]
    conditions, = [j for j, t in enumerate(pages) if t.startswith("Conditions et hypothèses")]
    legal, = [j for j, t in enumerate(pages) if t.startswith("Bases légales")]
    assert 0 < conditions < legal
    assert any(p.get("/Annots") for p in pdf.pages[legal:])
    print(f"PDF {i} vérifié, conditions page {conditions+1}, bases légales page {legal+1}.")
