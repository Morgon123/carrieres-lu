"""Recette embarquée : uniquement des données fictives, fichiers dans un dossier de test explicite."""
from datetime import date
import os
from pathlib import Path
import socket
import sys
from unittest.mock import patch


def recette(destination):
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PySide6.QtWidgets import QApplication, QTableWidgetItem, QFileDialog
    from desktop.__main__ import Fenetre
    from desktop.widgets import ChampDate, afficher_iso, style_application
    from desktop.service import simuler, valeurs_initiales
    from app.engine.calcul import Referentiel
    from openpyxl import load_workbook
    # Utiliser un dossier neuf ; ne pas écraser de documents de l'utilisateur.
    destination.mkdir(parents=True, exist_ok=False)
    app = QApplication([])
    style_application(app)
    from desktop.base_dossiers import BaseDossiers
    base = BaseDossiers(destination / "recette.sqlite3")
    w = Fenetre(base)
    def message(titre, texte):
        raise AssertionError(titre + " : " + texte)
    w.message = message
    w.demander_description = lambda choix: "Recette fictive"
    try:
        with patch.object(socket, "socket", side_effect=AssertionError("Réseau Python interdit")):
            for statut, sg, suffixe in (("FONCTIONNAIRE", "B1_ADMIN", "fonctionnaire"),
                                       ("EMPLOYE", "E_B1_ADMIN", "employe")):
                w.effacer()
                v = dict(valeurs_initiales(), statut=statut, groupe="B1", sous_groupe_id=sg,
                         matricule="0000000000001" if statut=="FONCTIONNAIRE" else "0000000000002", nom="Exemple", prenom="Élodie", naissance="1990-07-26",
                         nomination_provisoire="2022-01-01", examen="2039-11-19",
                         periodes=[dict(employeur="Employeur fictif 1", debut="2015-08-15", fin="2020-05-31"),
                                   dict(employeur="Employeur fictif 2", debut="2020-06-01", fin="2021-12-31")])
                assert not w.calculer_btn.isEnabled()
                for k in ("matricule","nom","prenom","naissance"):
                    champ = w.champs[k]
                    champ.setText(afficher_iso(v[k]) if isinstance(champ,ChampDate) else v[k])
                w.enregistrer_personne()
                assert w.calculer_btn.isEnabled()
                assert not base.revisions(v["matricule"])
                w.effacer()
                w.charger_personne(v["matricule"])
                assert w.dossier_ouvert == v["matricule"] and w.revision_ouverte is None
                w.statut.setCurrentIndex(w.statut.findData(statut))
                w.groupe.setCurrentIndex(w.groupe.findData("B1"))
                w.sous_groupe.setCurrentIndex(w.sous_groupe.findData(sg))
                for k, champ in w.champs.items():
                    champ.setText(afficher_iso(v[k]) if isinstance(champ, ChampDate) else v[k])
                for p in v["periodes"]:
                    w.ajouter_periode()
                    i = w.periodes.rowCount()-1
                    w.periodes.setItem(i,0,QTableWidgetItem(p["employeur"]))
                    for j,k in ((1,"debut"),(2,"fin")):
                        w.periodes.cellWidget(i,j).setText(afficher_iso(p[k]))
                w.champs["nomination_provisoire"].setText("01012022")
                assert w.champs["nomination_provisoire"].text() == "01-01-2022"
                assert "01-01-2024" in w.periode_auto.text()
                w.champs["nomination_provisoire"].setText("31022022")
                assert w.champs["nomination_provisoire"].property("invalide")
                assert "Fin : —" in w.periode_auto.text()
                w.champs["nomination_provisoire"].setText("01012022")
                assert not w.champs["nomination_provisoire"].property("invalide")
                w.calculer()
                assert w.simulation is not None
                assert w.pdf_btn.isEnabled() and w.xlsx_btn.isEnabled()
                assert w.carriere.rowCount() > 0
                assert "Bases légales" in w.conditions.toPlainText()
                assert w.simulation.resultat == simuler(v, Referentiel()).resultat
                assert w.simulation.resultat.bonification_mois == 100
                assert w.simulation.resultat.nomination_definitive == date(2024,1,1)
                for format, btn in (("pdf", w.pdf_btn), ("xlsx", w.xlsx_btn)):
                    chemin = destination / (suffixe + "." + format)
                    with patch.object(QFileDialog, "getSaveFileName", return_value=(str(chemin),"")):
                        btn.trigger()
                    assert chemin.stat().st_size > 1000
                wb = load_workbook(destination / (suffixe + ".xlsx"))
                assert wb.active["I3"].value == "Élodie Exemple"
                assert wb.active["B15"].value == "Employeur fictif 1"
                wb.close()
                assert (destination / (suffixe + ".pdf")).read_bytes().startswith(b"%PDF-")
                w.enregistrer()
                rev = w.revision_ouverte
                assert base.ouvrir(v["matricule"],rev)["numero"] == 1
                assert w.champs["matricule"].isReadOnly()
                assert len(base.chercher(matricule=v["matricule"],nom="EXEM",prenom="elodie"))==1
                w.effacer()
                with patch("desktop.__main__.simuler",side_effect=AssertionError("Recalcul implicite interdit")):
                    w.ouvrir_dossier(v["matricule"], rev)
                assert w.archive is not None
                assert w.champs["prenom"].text()=="Élodie"
                assert w.pdf_btn.isEnabled()
                assert w.archive["pdf"].startswith(b"%PDF-")
                assert "href=" in w.conditions.toHtml()
                w.reduction.setValue(3)
                w.calculer()
                with patch.object(w,"choisir_enregistrement",return_value="nouvelle"):
                    w.enregistrer()
                rev2 = w.revision_ouverte
                assert rev2 != rev
                assert base.ouvrir(v["matricule"],rev2)["numero"] == 2
                w.reduction.setValue(6)
                w.calculer()
                with patch.object(w,"choisir_enregistrement",return_value="remplacer"):
                    w.enregistrer()
                assert w.revision_ouverte == rev2
                w.onglets.setCurrentIndex(0)
                w.revisions.setCurrentIndex(w.revisions.findData(rev))
                assert w.revision_ouverte == rev and w.onglets.currentIndex() == 0
                w.charger_personne(v["matricule"])
                assert w.revision_ouverte == rev2 and w.revisions.currentData() == rev2
                assert base.ouvrir(v["matricule"],rev2)["entrees"]["reduction"] == "6"
                base.supprimer_revision(v["matricule"],rev)
                assert len(base.revisions(v["matricule"])) == 1
                base.supprimer_revision(v["matricule"],rev2)
                w.effacer()
                w.charger_personne(v["matricule"])
                assert w.revision_ouverte is None
                assert base.personne(v["matricule"])["naissance"] == v["naissance"]
                w.champs["nom"].setText("Autre simulation")
                assert not w.pdf_btn.isEnabled() and w.simulation is None
            w.effacer()
            assert w.periodes.rowCount() == 0
            assert not w.champs["nom"].text()
            assert not w.xlsx_btn.isEnabled()
        for module in ("fastapi", "uvicorn", "app.main", "PySide6.QtWebEngineWidgets"):
            assert module not in sys.modules
        (destination / "SUCCES.txt").write_text("Recette autonome réussie : Qt, calculs, références, PDF/XLSX et effacement.\n", encoding="utf-8")
        return 0
    finally:
        w.close()
        base.fermer()
