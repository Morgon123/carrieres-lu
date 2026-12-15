"""Test réel du formulaire dans Chromium (Playwright, dépendance de test uniquement)."""
from pathlib import Path
from shutil import which
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright, expect
from app.main import app

ROOT = Path(__file__).resolve().parents[1]


def main():
    html = TestClient(app).get("/").text.replace(
        '<script defer src="/static/formulaire.js"></script>', "")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=which('google-chrome') or which('chromium'))
        page = browser.new_page(locale="fr-FR")
        erreurs_js = []
        page.on("pageerror", lambda e: erreurs_js.append(str(e)))
        page.set_content(html)
        page.add_style_tag(path=ROOT / "app/static/style.css")
        page.add_script_tag(path=ROOT / "app/static/formulaire.js")
        # Observer si le code autorise la soumission, sans navigation.
        page.evaluate("""() => {
            window.soumissions = [];
            document.getElementById("dossier").addEventListener("submit", e => {
                window.soumissions.push(e.defaultPrevented);
                e.preventDefault();
            });
        }""")
        page.locator('input[name="nom"]').fill("Cas fictif")
        page.locator("#naissance").fill("1981-09-17")
        page.locator("#groupe").select_option("B1")
        page.locator("#sous_groupe_id").select_option("B1_ADMIN")
        entree = page.locator("#nomination_provisoire")
        entree.focus()
        # Événements émis pendant la saisie segmentée de l'année.
        for valeur in ("0002-01-01","0020-01-01","0202-01-01","2026-01-01"):
            entree.evaluate("""(el,v) => {
                el.value=v;
                el.dispatchEvent(new Event('input',{bubbles:true}));
                el.dispatchEvent(new Event('change',{bubbles:true}));
            }""", valeur)
            expect(page.locator("#erreur_entree")).to_be_hidden()
        page.locator("#reduction").focus()
        expect(page.locator("#nomination_definitive")).to_have_text("01/01/2028")
        examen = page.locator("#examen")
        examen.fill("2027-12-31")
        page.locator("#formation_12").focus()
        expect(page.locator("#examen + .field-error")).to_contain_text(
            "strictement postérieure à la nomination définitive")
        bouton = page.get_by_role("button", name="Calculer la carrière")
        bouton.click()
        expect(page.locator("#erreurs_formulaire")).to_be_visible()
        expect(page.locator("#examen + .field-error")).to_be_visible()
        expect(examen).to_be_focused()
        assert page.evaluate("window.soumissions") == [True]

        examen.fill("2028-01-02")
        page.locator("#formation_12").focus()
        expect(page.locator("#examen + .field-error")).to_be_hidden()
        page.locator("#formation_12").fill("2028-02-10")
        page.locator("#formation_30").fill("2028-02-09")
        bouton.click()
        expect(page.locator("#formation_30 + .field-error")).to_contain_text(
            "strictement postérieure à l’accomplissement")
        assert page.evaluate("window.soumissions") == [True, True], page.evaluate("window.soumissions")
        page.locator("#formation_30").fill("2028-02-11")
        bouton.click()
        expect(page.locator("#erreurs_formulaire")).to_be_hidden()
        assert page.evaluate("window.soumissions") == [True, True, False], page.evaluate("window.soumissions")

        page.locator("#reduction").fill("13")
        expect(page.locator("#erreur_reduction")).to_be_visible()
        page.locator("#reduction").fill("0")
        expect(page.locator("#erreur_reduction")).to_be_hidden()

        page.locator("#ajouter").click()
        periode = page.locator("#periodes .periode").last
        periode.locator('[name="employeur"]').fill("Cas fictif")
        periode.locator('[name="debut"]').fill("1980-01-01")
        periode.locator('[name="fin"]').fill("2026-01-01")
        bouton.click()
        expect(periode.locator('[name="debut"] + .field-error')).to_contain_text(
            "date de naissance")
        expect(periode.locator('[name="fin"] + .field-error')).to_contain_text(
            "strictement antérieure")
        assert page.evaluate("window.soumissions")[-1] is True
        periode.locator('[name="debut"]').fill("2020-01-01")
        periode.locator('[name="fin"]').fill("2025-12-31")
        bouton.click()
        assert page.evaluate("window.soumissions")[-1] is False

        assert not erreurs_js, erreurs_js
        browser.close()
        print("Chromium : saisie des dates, erreurs visibles, blocage et correction OK.")


if __name__ == "__main__":
    main()
