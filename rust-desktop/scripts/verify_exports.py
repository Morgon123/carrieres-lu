"""Read real exports independently, including their annotations and metadata."""
import csv
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

from pypdf import PdfReader

out = Path(os.environ["RUNNER_TEMP"]) / "carrieres-rust-recette"
assert not list(out.glob("*.xlsx"))
assert not (out / "annule.clubak").exists() and not (out / "annule.txt").exists()
sources = Path(__file__).resolve().parents[2] / "data" / "references_legales.csv"
with sources.open(encoding="utf-8-sig", newline="") as file:
    allowed = {r["url"] for r in csv.DictReader(file, delimiter=";")}

for name in ("test-0", "test-1", "simulation"):
    path = out / f"{name}.pdf"
    pdf = PdfReader(path, strict=True)
    raw = path.read_bytes()
    assert not pdf.get_fields() and pdf.metadata is None
    assert "/Info" not in pdf.trailer and set(pdf.root_object) == {"/Type", "/Pages"}
    assert all(key not in raw for key in (
        b"/Metadata", b"/EmbeddedFiles", b"/JavaScript", b"/OpenAction",
        b"/AcroForm", b"/Launch", b"/Author", b"/Creator", b"/Producer",
    ))
    pages = [p.extract_text().strip() for p in pdf.pages]
    text = "\n".join(pages)
    assert "01/08/2026" in pages[0] and "17-03-1970" in pages[0]
    if name == "simulation":
        assert "Simulation rapide" in pages[0] and "Exemple" not in text
    else:
        assert "Élodie Exemple" in pages[0]
    for private in ("0000000000000", "0000000000001", "0000000000002", "Test fictif",
                    "phrase de démonstration temporaire", "nouveau secret de test"):
        assert private not in text and private.encode("cp1252") not in raw
    assert not re.search(r"\b[A-Z2-7]{4}(?:-[A-Z2-7]{4}){7}\b", text)
    conditions, = [j for j, t in enumerate(pages) if t.startswith("Conditions et hypothèses")]
    legal, = [j for j, t in enumerate(pages) if t.startswith("Bases légales")]
    assert 0 < conditions < legal
    if name != "test-1":
        career = " ".join(" ".join(pages[:conditions]).split())
        assert career.count("Examen de promotion supposé réussi") == 1
    assert any(p.get("/Annots") for p in pdf.pages[legal:])
    for index, page in enumerate(pdf.pages):
        for ref in page.get("/Annots", []):
            annot = ref.get_object()
            assert index >= legal and annot["/Subtype"] == "/Link"
            action = annot["/A"]
            assert set(action) == {"/S", "/URI"} and action["/S"] == "/URI"
            uri = action["/URI"]
            assert uri in allowed and urlsplit(uri).scheme == "https"
    print(f"{name}.pdf vérifié, conditions page {conditions+1}, bases légales page {legal+1}.")
