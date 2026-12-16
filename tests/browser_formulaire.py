"""Navigateur réel, serveur Uvicorn local et inspection des POST sortants."""
from shutil import which
from urllib.parse import parse_qs
from pathlib import Path
from io import BytesIO
from pypdf import PdfReader
from openpyxl import load_workbook
import os
import subprocess
import sys
import time

import httpx
from playwright.sync_api import sync_playwright, expect

ORIGINE = "http://127.0.0.1:8097"


def navigateur():
    requetes = []
    marqueurs = ('LOCAL-NOM', 'LOCAL-ANCIEN', 'LOCAL-RECENT')
    externes = []
    fuites = []

    def serveur(route):
        req = route.request
        if not req.url.startswith(ORIGINE+"/"):
            externes.append(req.url)
            route.abort()
            return
        if req.method == "POST":
            champs = parse_qs(req.post_data or "", keep_blank_values=True)
            if "nom" in champs or "employeur" in champs or any(
                    m in (req.post_data or "") or m in req.url for m in marqueurs):
                fuites.append(req.url)
                route.abort()
                return
            requetes.append(req.url[len(ORIGINE):])
        route.continue_()

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=which("google-chrome") or which("chromium"))
        page = browser.new_page(locale="fr-FR")
        page.route("**/*", serveur)
        erreurs_js = []
        page.on("pageerror", lambda e: erreurs_js.append(str(e)))
        page.on("console", lambda m: erreurs_js.append(m.text)
                if m.type == "error" and "Content Security Policy" in m.text else None)

        def preparer(statut="FONCTIONNAIRE", groupe="B1", sg="B1_ADMIN"):
            page.goto(ORIGINE+"/")
            page.locator('#nom-local').fill("Cas fictif")
            page.locator("#naissance").fill("1981-09-17")
            page.locator("#statut").select_option(statut)
            page.locator("#groupe").select_option(groupe)
            page.locator("#sous_groupe_id").select_option(sg)
            page.locator("#nomination_provisoire").fill("2026-01-01")

        def soumettre(statut=422):
            with page.expect_response(lambda r:r.url==ORIGINE+"/calculer" and r.request.method=="POST") as nav:
                page.get_by_role("button", name="Calculer la carrière").click()
            assert nav.value.status == statut, nav.value.status
            expect(page.locator("main")).not_to_have_attribute("aria-busy","true")
            if statut == 422:
                expect(page.locator("#erreur")).to_be_visible()
                expect(page.locator("#resultats")).to_have_count(0)
            else:
                expect(page.locator("#resultats")).to_be_visible()
                expect(page.locator("#erreur")).to_have_count(0)

        def message(champ, texte):
            expect(page.locator("#erreur")).to_contain_text(texte)
            expect(page.locator("#erreur-"+champ)).to_be_visible()
            expect(page.locator("#erreur-"+champ)).to_contain_text(texte)

        preparer()
        entree=page.locator("#nomination_provisoire")
        entree.focus()
        for valeur in ("0002-01-01","0020-01-01","0202-01-01","2026-01-01"):
            entree.evaluate("""(el,v) => {
                el.value=v;
                el.dispatchEvent(new Event('input',{bubbles:true}));
                el.dispatchEvent(new Event('change',{bubbles:true}));
            }""",valeur)
            expect(page.locator("#erreur-nomination_provisoire")).to_be_hidden()
            assert entree.get_attribute("min") is None
        page.locator("#reduction").focus()
        expect(page.locator("#nomination_definitive")).to_have_text("01/01/2028")

        # Une seule pression du bouton pour plusieurs erreurs simultanées.
        page.locator("#examen").fill("2027-12-31")
        page.locator("#formation_12").fill("2028-01-01")
        page.locator("#formation_30").fill("2027-12-30")
        soumettre()
        for champ in ("examen","formation_12","formation_30"):
            message(champ,"strictement postérieure à la nomination définitive")
        message("formation_30","date d’accomplissement")
        expect(page.locator("#examen")).to_have_value("2027-12-31")
        page.locator("#examen").fill("2028-01-02")
        page.locator("#formation_12").fill("2028-01-02")
        page.locator("#formation_30").fill("2028-01-03")
        soumettre(200)

        # Toutes les bornes, y compris les égalités, pour les deux statuts.
        for statut,sg in [("FONCTIONNAIRE","B1_ADMIN"),("EMPLOYE","E_B1_ADMIN")]:
            for date_entree in ("1981-09-01","1981-09-17","2026-01-02"):
                preparer(statut,sg=sg)
                page.locator("#nomination_provisoire").fill(date_entree)
                soumettre()
                message("nomination_provisoire",
                        "date de naissance" if date_entree.startswith("1981") else "premier jour du mois")
            for champ in ("examen","formation_12","formation_30"):
                for date_invalide in ("2027-12-31","2028-01-01"):
                    preparer(statut,sg=sg)
                    page.locator("#"+champ).fill(date_invalide)
                    soumettre()
                    message(champ,"strictement postérieure")
            for valeur in ("13","-1","1.5"):
                preparer(statut,sg=sg)
                page.locator("#reduction").fill(valeur)
                expect(page.locator("#erreur-reduction")).to_be_visible()
                soumettre()
                message("reduction","compris entre 0 et 12 mois")
            preparer(statut,sg=sg)
            page.locator("#formation_12").fill("2029-01-02")
            page.locator("#formation_30").fill("2029-01-02")
            soumettre()
            message("formation_30","date d’accomplissement")
            page.locator("#formation_30").fill("2029-01-03")
            soumettre(200)

        for premier,second in [("2029-01-03","2029-01-02"),("2029-01-02","2029-01-02"),
                               ("","2028-01-01")]:
            preparer(groupe="C2bis",sg="C2bis_TRANSPORT")
            page.locator("#examen").fill(premier)
            page.locator("#examen_2").fill(second)
            soumettre()
            message("examen_2","premier examen de promotion" if premier else "nomination définitive")
        page.locator("#examen_2").fill("2029-01-02")
        soumettre(200)

        preparer()
        def periode(debut,fin):
            page.locator("#ajouter").click()
            tr=page.locator("#periodes .periode").last
            tr.locator('.employeur-local').fill("Cas fictif")
            tr.locator('[name="debut"]').fill(debut)
            tr.locator('[name="fin"]').fill(fin)
        periode("1981-09-17","2026-01-01")
        periode("2024-01-01","2023-01-01")
        periode("2020-01-01","2021-01-01")
        soumettre()
        message("debut_1","date de naissance")
        message("fin_1","strictement antérieure")
        message("fin_2","ne peut pas précéder le début")
        message("debut_3","chevauchement")
        tr=page.locator("#periodes .periode")
        tr.nth(0).locator('[name="debut"]').fill("2010-01-01")
        tr.nth(0).locator('[name="fin"]').fill("2019-01-01")
        tr.nth(1).locator('[name="fin"]').fill("2025-12-31")
        soumettre(200)

        preparer(groupe="A1",sg="A1_ENSEIGNEMENT")
        expect(page.locator("#label_formation_12")).to_have_text("Accomplissement des 12 jours de formation continue")
        page.locator("#sous_groupe_id").select_option("A1_ADMIN")
        expect(page.locator("#label_formation_12")).to_have_text("Accomplissement du cycle de management public")
        page.locator("#sous_groupe_id").select_option("A1_ENSEIGNEMENT")
        page.locator("#formation_12").fill("2041-03-15")
        page.locator("#formation_30").fill("2049-08-02")
        soumettre(200)
        expect(page.locator(".identity-group")).to_contain_text("A1 — Enseignement")
        preparer("EMPLOYE","A1","E_A1_ADMIN")
        expect(page.locator('#sous_groupe_id option[value="A1_ENSEIGNEMENT"]')).to_have_count(0)

        for groupe in ("A1","A2","B1"):
            preparer("EMPLOYE",groupe,"E_"+groupe+"_ENSEIGNEMENT")
            expect(page.locator("#premier_examen")).to_be_hidden()
            expect(page.locator("#examen")).to_be_disabled()
            expect(page.locator("#examen_non_reussi")).to_be_disabled()
            if groupe == "B1":
                expect(page.locator("#champ_formation_12")).to_be_visible()
                page.locator("#sous_groupe_id").select_option("E_B1_ADMIN")
                expect(page.locator("#premier_examen")).to_be_visible()
                page.locator("#examen_non_reussi").check()
                page.locator("#sous_groupe_id").select_option("E_B1_ENSEIGNEMENT")
                expect(page.locator("#premier_examen")).to_be_hidden()
                expect(page.locator("#examen_non_reussi")).to_be_disabled()
            else:
                expect(page.locator("#champ_formation_12")).to_be_hidden()
            soumettre(200)
            expect(page.locator(".identity-group")).to_contain_text(groupe+" — Enseignement")
            expect(page.locator("#bases-legales")).to_contain_text("Loi du 26.07.2023 — Enseignement musical")

        # Simulation sans identifiants personnels.
        preparer()
        page.locator('#nom-local').fill("")
        page.locator("#ajouter").click()
        tr = page.locator("#periodes .periode").last
        tr.locator('[name="debut"]').fill("2010-01-01")
        tr.locator('[name="fin"]').fill("2011-01-01")
        soumettre(200)
        expect(page.locator(".identity-name")).to_have_text("Simulation sans nom")
        expect(page.locator("#table-bonification")).to_contain_text("Période 1")
        expect(page.locator(".privacy-notice")).to_be_visible()
        page.goto(ORIGINE+"/confidentialite")
        expect(page.locator("h1")).to_have_text("Confidentialité des données")

        # Vérification du chemin de secours sans JavaScript.
        sans = browser.new_page(java_script_enabled=False)
        sans.route("**/*",serveur)
        sans.goto(ORIGINE+"/")
        expect(sans.locator("#nom-local")).to_be_disabled()
        sans.locator("#naissance").fill("1981-09-17")
        sans.locator("#groupe").select_option("B1")
        sans.locator("#sous_groupe_id").select_option("B1_ADMIN")
        sans.locator("#nomination_provisoire").fill("2026-01-01")
        sans.locator("#examen").fill("2027-01-01")
        with sans.expect_navigation(wait_until="domcontentloaded") as nav:
            sans.get_by_role("button",name="Calculer la carrière").click()
        assert nav.value.status == 422, nav.value.status
        expect(sans.locator("#erreur")).to_contain_text("Examen de promotion")
        expect(sans.locator("#erreur-examen")).to_be_visible()
        # Identifiants dans le DOM seulement ; ordre des périodes différent du tri serveur.
        preparer()
        page.locator("#nom-local").fill("LOCAL-NOM Élodie <script>")
        periode("2020-01-01","2021-01-01")
        periode("2010-01-01","2011-01-01")
        page.locator(".employeur-local").nth(0).fill("LOCAL-RECENT & État")
        page.locator(".employeur-local").nth(1).fill("LOCAL-ANCIEN <test>")
        page.locator("#reduction").fill("13")
        soumettre()
        expect(page.locator("#nom-local")).to_have_value("LOCAL-NOM Élodie <script>")
        expect(page.locator(".employeur-local").nth(1)).to_have_value("LOCAL-ANCIEN <test>")
        page.locator("#reduction").fill("0")
        soumettre(200)
        expect(page.locator(".identity-name")).to_have_text("LOCAL-NOM Élodie <script>")
        expect(page.locator('#table-bonification [data-periode="Période 2"]')).to_have_text("LOCAL-ANCIEN <test>")
        expect(page.locator('#table-bonification [data-periode="Période 1"]')).to_have_text("LOCAL-RECENT & État")
        assert page.evaluate("localStorage.length + sessionStorage.length")==0
        expect(page.locator("main > .avertissement")).to_be_visible()
        expect(page.locator("#resultats .print-only")).to_be_hidden()
        page.emulate_media(media="print")
        expect(page.locator("#resultats .print-only")).to_be_visible()
        page.emulate_media(media="screen")
        for bouton in ("Exporter vers PDF","Exporter vers Excel"):
            with page.expect_download(timeout=20000) as ev:
                page.get_by_role("button",name=bouton).click()
            chemin=Path(ev.value.path())
            if bouton.endswith("PDF"):
                pdf=PdfReader(chemin)
                champs=pdf.get_fields()
                assert champs["nom"]["/V"]=="LOCAL-NOM Élodie <script>"
                assert champs["employeur_1"]["/V"]=="LOCAL-RECENT & État"
                assert champs["employeur_2"]["/V"]=="LOCAL-ANCIEN <test>"
                assert not int(champs["nom"].get("/Ff",0)) & 1
                assert all("Projet privé indépendant, non officiel." in " ".join(p.extract_text().split()) for p in pdf.pages)
            else:
                wb=load_workbook(BytesIO(chemin.read_bytes()))
                assert wb.active["I3"].value=="LOCAL-NOM Élodie <script>"
                assert wb.active["B15"].value=="LOCAL-ANCIEN <test>"
                assert wb.active["B16"].value=="LOCAL-RECENT & État"
                assert wb.active["B17"].value=="Service provisoire"
                for sheet in wb:
                    assert "SIMULATION NON OFFICIELLE" in sheet["B2"].value
                    assert "Simulation non officielle" in sheet.oddFooter.center.text
                wb.close()
        expect(page.locator("main")).to_have_attribute("aria-busy","false")
        page.get_by_role("button",name="Effacer les identifiants locaux").click()
        expect(page.locator("#nom-local")).to_have_value("")
        expect(page.locator(".identity-name")).to_have_text("Simulation sans nom")
        expect(page.locator('#table-bonification [data-periode="Période 2"]')).to_have_text("Période 2")
        # Une chaîne de formule locale doit rester du texte dans Excel.
        page.locator("#nom-local").fill("=1+1")
        page.locator(".employeur-local").nth(0).fill("@SUM(1,2)")
        soumettre(200)
        with page.expect_download(timeout=20000) as ev:
            page.get_by_role("button",name="Exporter vers Excel").click()
        wb=load_workbook(BytesIO(Path(ev.value.path()).read_bytes()))
        assert wb.active["I3"].value=="=1+1" and wb.active["I3"].data_type=="s"
        assert wb.active["B16"].value=="@SUM(1,2)" and wb.active["B16"].data_type=="s"
        assert not any(c.data_type=="f" for ws in wb for row in ws for c in row)
        wb.close()
        assert "/imprimer" in requetes and "/exporter" in requetes
        assert not externes, externes
        assert not fuites, fuites
        assert not erreurs_js, erreurs_js
        browser.close()
        print("Chromium : calculs, corrections, secours sans JS, identifiants locaux, PDF/XLSX et absence d'identifiants dans les POST OK.")


def main():
    env = {k:v for k,v in os.environ.items()
           if not k.startswith(("RAILWAY_", "CARRIERES_"))}
    env["CARRIERES_MODE"]="local"
    proc=subprocess.Popen([sys.executable,"-m","uvicorn","app.main:app",
                           "--host","127.0.0.1","--port","8097",
                           "--no-access-log","--no-proxy-headers"],env=env)
    try:
        for _ in range(50):
            try:
                if httpx.get(ORIGINE+"/health",timeout=1,trust_env=False).status_code==200:
                    break
            except httpx.HTTPError:
                pass
            if proc.poll() is not None:
                raise RuntimeError("Le serveur de test s'est arrêté.")
            time.sleep(.2)
        else:
            raise RuntimeError("Le serveur de test est indisponible.")
        navigateur()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


if __name__ == "__main__":
    main()
