"""Essais du prototype hors ligne, données exclusivement fictives."""
from datetime import date
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import sqlite3
import json
import unittest
from unittest.mock import patch

from PySide6.QtWidgets import QApplication, QTableWidgetItem, QFileDialog, QMessageBox
from PySide6.QtCore import QUrl
from desktop.conditions import conditions_html, lien_autorise, ConditionsBrowser
from PySide6.QtTest import QTest
from desktop.widgets import ChampDate, afficher_iso, iso_saisie, style_application
from openpyxl import load_workbook
from pypdf import PdfReader

from app.engine.calcul import Referentiel, ErreurCalcul, calculer, Dossier, Periode
from desktop.service import simuler, valeurs_initiales, identite_valide, resultat_serialise
from desktop.base_dossiers import BaseDossiers, ErreurBase, DDL_V1, IDENTITE
from desktop.__main__ import Fenetre


def donnees(statut="FONCTIONNAIRE", sg="B1_ADMIN"):
    return dict(valeurs_initiales(), statut=statut, sous_groupe_id=sg, groupe="B1",
                matricule="0000000000001", nom="Exemple", prenom="Élodie", naissance="1990-07-26",
                nomination_provisoire="2022-01-01", examen="2039-11-19",
                periodes=[dict(employeur="Employeur fictif 1", debut="2015-08-15", fin="2020-05-31"),
                          dict(employeur="Employeur fictif 2", debut="2020-06-01", fin="2021-12-31")])


class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = Referentiel()

    def test_reference_b1_et_exports(self):
        for statut, sg in (("FONCTIONNAIRE","B1_ADMIN"),("EMPLOYE","E_B1_ADMIN")):
            with self.subTest(statut=statut), patch("socket.socket", side_effect=AssertionError("Réseau Python interdit")):
                s = simuler(donnees(statut, sg), self.ref)
                direct = Dossier("Élodie Exemple", date(1990,7,26), date(2022,1,1), sg,
                    periodes=(Periode("Employeur fictif 1",date(2015,8,15),date(2020,5,31)),
                              Periode("Employeur fictif 2",date(2020,6,1),date(2021,12,31))),
                    examen=date(2039,11,19))
                self.assertEqual(s.resultat, calculer(direct,self.ref))
                self.assertEqual(s.resultat.bonification_mois,100)
                self.assertEqual(s.resultat.nomination_definitive,date(2024,1,1))
                self.assertTrue(list(s.lignes()))
                self.assertTrue(s.bases())
                pdf = PdfReader(BytesIO(s.exporter("pdf")))
                self.assertFalse(pdf.get_fields())
                self.assertIn("Élodie Exemple", pdf.pages[0].extract_text())
                self.assertIn("Employeur fictif 1", " ".join(p.extract_text() for p in pdf.pages))
                self.assertTrue(all("Projet privé indépendant" in " ".join(p.extract_text().split()) for p in pdf.pages))
                wb = load_workbook(BytesIO(s.exporter("xlsx")))
                self.assertEqual(wb.active["I3"].value,"Élodie Exemple")
                self.assertEqual(wb.active["B15"].value,"Employeur fictif 1")
                self.assertEqual(wb.active["B2"].value,"SIMULATION NON OFFICIELLE — Résultats indicatifs")
                wb.close()

    def test_validation_et_enseignement(self):
        v = donnees()
        with self.assertRaises(ErreurCalcul):
            simuler(dict(v,reduction="13"),self.ref)
        with self.assertRaises(ErreurCalcul):
            simuler(dict(v,sous_groupe_id="E_B1_ADMIN"),self.ref)
        with self.assertRaises(ErreurCalcul):
            simuler(dict(v,naissance=""),self.ref)
        with self.assertRaises(ErreurCalcul):
            simuler(dict(v,periodes=v["periodes"]*51),self.ref)
        s = simuler(dict(donnees("EMPLOYE","E_B1_ENSEIGNEMENT"),examen_non_reussi=True), self.ref)
        self.assertIsNone(s.dossier.examen)
        self.assertFalse(s.dossier.examen_non_reussi)

    def test_libelles_litteraux_excel(self):
        s = simuler(dict(donnees(), prenom="=1+1"),self.ref)
        wb = load_workbook(BytesIO(s.exporter("xlsx")))
        self.assertEqual(wb.active["I3"].value,"=1+1 Exemple")
        self.assertEqual(wb.active["I3"].data_type,"s")
        wb.close()

    def test_pas_de_serveur_importe(self):
        for module in ("fastapi", "uvicorn", "app.main", "PySide6.QtWebEngineWidgets"):
            self.assertNotIn(module, sys.modules)


class BaseTests(unittest.TestCase):
    def test_identite(self):
        for matricule in ("", "123", "12345678901234", "abcdefghijklm", "１２３４５６７８９０１２３"):
            with self.subTest(matricule=matricule), self.assertRaises(ErreurCalcul):
                identite_valide(dict(donnees(),matricule=matricule))
        for cle in ("nom","prenom"):
            with self.assertRaises(ErreurCalcul):
                identite_valide(dict(donnees(), **{cle:" "}))
        self.assertEqual(identite_valide(donnees()),("0000000000001","Exemple","Élodie"))

    def test_stockage_revisions_recherche(self):
        with TemporaryDirectory() as tmp:
            chemin = Path(tmp)/"dossiers.sqlite3"
            v = donnees()
            s = simuler(v,Referentiel())
            fiche = s.fiche()
            resultat = resultat_serialise(s.resultat)
            pdf,xlsx = s.exporter("pdf"),s.exporter("xlsx")
            b = BaseDossiers(chemin)
            try:
                with self.assertRaises(ErreurBase):
                    b.enregistrer(v,fiche,resultat,pdf,xlsx)
                b.creer_personne(v)
                self.assertEqual(b.chercher()[0]["nombre"],0)
                with self.assertRaises(ErreurBase):
                    b.creer_personne(v)
                rev = b.enregistrer(v,fiche,resultat,pdf,xlsx,dossier_ouvert=v["matricule"])
                self.assertEqual(b.ouvrir(v["matricule"],rev)["numero"],1)
                self.assertEqual(len(b.chercher(matricule="0001",nom="EXEM",prenom="elodie")),1)
                self.assertEqual(b.chercher(nom="' OR 1=1 --"),[])
                self.assertEqual(b.chercher(nom="%"),[])
                self.assertEqual(b.chercher()[0]["nombre"],1)
                v2 = dict(v, reduction="6")
                s2 = simuler(v2,Referentiel())
                rev2 = b.enregistrer(v2,s2.fiche(),resultat_serialise(s2.resultat),
                    s2.exporter("pdf"),s2.exporter("xlsx"),dossier_ouvert=v["matricule"],parent_id=rev)
                self.assertEqual(len(b.revisions(v["matricule"])),2)
                self.assertEqual(b.chercher()[0]["revision"],rev2)
            finally:
                b.fermer()
            b = BaseDossiers(chemin)
            try:
                archive = b.ouvrir(v["matricule"],rev)
                self.assertEqual(archive["entrees"],v)
                self.assertEqual(archive["resultat"],resultat)
                self.assertEqual(archive["pdf"],pdf)
                self.assertEqual(archive["xlsx"],xlsx)
                self.assertEqual(archive["fiche"]["lignes"],[list(x) for x in fiche["lignes"]])
                self.assertEqual(b.ouvrir(v["matricule"],rev2)["entrees"]["reduction"],"6")
                b.supprimer(v["matricule"])
                self.assertFalse(b.chercher())
                self.assertEqual(b.revisions(v["matricule"]),[])
            finally:
                b.fermer()


    def test_remplacement_et_suppression_revision(self):
        b = BaseDossiers(":memory:")
        v = donnees()
        m = v["matricule"]
        autre = dict(v,matricule="0000000000002",nom="Autre")
        def sauver(v, **options):
            s = simuler(v,Referentiel())
            return b.enregistrer(v,s.fiche(),resultat_serialise(s.resultat),
                                 s.exporter("pdf"),s.exporter("xlsx"),dossier_ouvert=v["matricule"],**options)
        try:
            b.creer_personne(v)
            b.creer_personne(autre)
            r1 = sauver(v,description="Calcul initial")
            a1 = sauver(autre)
            r2 = sauver(dict(v,reduction="3"),parent_id=r1)
            self.assertEqual(b.ouvrir(autre["matricule"],a1)["numero"],1)
            self.assertEqual(b.ouvrir(m,r2)["numero"],2)
            avant = b.ouvrir(m,r2)
            original = b.ouvrir(m,r1)
            self.assertEqual(sauver(dict(v,reduction="6"),parent_id=r1,remplacer_id=r1,
                description="Correction"),r1)
            nouveau = b.ouvrir(m,r1)
            self.assertEqual(nouveau["numero"],1)
            self.assertEqual(nouveau["cree_utc"],original["cree_utc"])
            self.assertGreater(nouveau["modifie_utc"],original["modifie_utc"])
            self.assertEqual(nouveau["description"],"Correction")
            self.assertEqual(nouveau["entrees"]["reduction"],"6")
            apres = b.ouvrir(m,r2)
            for cle in ("entrees","fiche","resultat","pdf","xlsx"):
                self.assertEqual(avant[cle],apres[cle])
            self.assertIsNone(apres["parent_id"])
            b.renommer_revision(m,r1,"Nouveau titre")
            self.assertEqual(b.ouvrir(m,r1)["description"],"Nouveau titre")
            self.assertEqual(b.ouvrir(m,r1)["pdf"],nouveau["pdf"])
            b.supprimer_revision(m,r2)
            r3 = sauver(v,parent_id=r1)
            self.assertEqual(b.ouvrir(m,r3)["numero"],3)
            b.supprimer_revision(m,r3)
            b.supprimer_revision(m,r1)
            self.assertEqual(b.revisions(m),[])
            self.assertEqual(b.personne(m)["nom"],"Exemple")
            r4 = sauver(v)
            self.assertEqual(b.ouvrir(m,r4)["numero"],4)
            self.assertFalse(b.conn.execute("PRAGMA foreign_key_check").fetchall())
            with self.assertRaises(ErreurBase):
                sauver(dict(v,naissance="1991-07-26"))
        finally:
            b.fermer()

    def test_migration_v1_avec_sauvegarde(self):
        with TemporaryDirectory() as tmp:
            chemin = Path(tmp)/"dossiers.sqlite3"
            v = donnees()
            autre = dict(v,matricule="0000000000002",nom="Autre")
            s = simuler(v,Referentiel())
            pdf,xlsx = s.exporter("pdf"),s.exporter("xlsx")
            fiche,resultat = json.dumps(s.fiche()),json.dumps(resultat_serialise(s.resultat))
            conn = sqlite3.connect(chemin)
            conn.executescript(DDL_V1)
            for p in (v,autre):
                conn.execute("INSERT INTO dossiers VALUES (?,?,?,?,?)",
                    (p["matricule"],p["nom"],p["prenom"],p["nom"].lower(),"elodie"))
            for id,p,parent in ((3,v,None),(7,autre,None),(9,v,3)):
                conn.execute("""INSERT INTO revisions
                    (id,matricule,parent_id,cree_utc,moteur,reference_statutaire,hash_catalogue,entrees,fiche,resultat,pdf,xlsx)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (id,p["matricule"],parent,"2026-12-16T10:00:00+00:00","v1","2026-08-01","hash",
                     json.dumps(p),fiche,resultat,pdf,xlsx))
            conn.commit()
            conn.close()
            b = BaseDossiers(chemin)
            try:
                self.assertEqual([r["numero"] for r in b.revisions(v["matricule"])],[2,1])
                self.assertEqual(b.revisions(autre["matricule"])[0]["numero"],1)
                self.assertEqual(b.personne(v["matricule"])["naissance"],v["naissance"])
                self.assertEqual(b.ouvrir(v["matricule"],9)["parent_id"],3)
                self.assertEqual(b.ouvrir(v["matricule"],9)["pdf"],pdf)
                self.assertEqual(b.ouvrir(v["matricule"],9)["xlsx"],xlsx)
                sauvegardes = list(Path(tmp).glob("*.bak"))
                self.assertEqual(len(sauvegardes),1)
                copie = sqlite3.connect(sauvegardes[0])
                try:
                    self.assertEqual(copie.execute("PRAGMA user_version").fetchone()[0],1)
                    self.assertEqual(copie.execute("SELECT count(*) FROM revisions").fetchone()[0],3)
                finally:
                    copie.close()
                b.supprimer_revision(v["matricule"],9)
                rev = b.enregistrer(v,s.fiche(),resultat_serialise(s.resultat),pdf,xlsx,dossier_ouvert=v["matricule"])
                self.assertEqual(b.ouvrir(v["matricule"],rev)["numero"],3)
            finally:
                b.fermer()
            b = BaseDossiers(chemin)
            try:
                self.assertEqual(len(list(Path(tmp).glob("*.bak"))),1)
                self.assertEqual(b.revisions(v["matricule"])[0]["numero"],3)
            finally:
                b.fermer()


class ConditionsTests(unittest.TestCase):
    def test_liens_et_ancien_format(self):
        s = simuler(donnees(),Referentiel()).fiche()
        html = conditions_html(s)
        self.assertIn("<h2",html)
        self.assertIn("<h3",html)
        self.assertIn('href="https://',html)
        ancien = dict(s)
        ancien.pop("conditions_structure")
        self.assertIn('href="https://',conditions_html(ancien))
        self.assertIn("<h3",conditions_html(ancien))
        for url in ("file:///tmp/test", "javascript:alert(1)", "https://evil.example/", "https://data.legilux.public.lu.evil.example/", "https://data.legilux.public.lu@evil.example/"):
            self.assertFalse(lien_autorise(url))
        self.assertTrue(lien_autorise("https://data.legilux.public.lu/test"))
        self.assertNotIn("<img",conditions_html({"conditions":"<img src=x>"}))


class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        style_application(cls.app)

    def test_parcours_et_effacement(self):
        w = Fenetre()
        try:
            self.assertFalse(w.pdf_btn.isEnabled())
            v = donnees()
            self.assertFalse(w.calculer_btn.isEnabled())
            for k in IDENTITE:
                champ = w.champs[k]
                champ.setText(afficher_iso(v[k]) if isinstance(champ,ChampDate) else v[k])
            w.enregistrer_personne()
            self.assertTrue(w.calculer_btn.isEnabled())
            self.assertEqual(w.base.revisions(v["matricule"]),[])
            self.assertEqual(w.liste.table.rowCount(),1)
            w.effacer()
            w.charger_personne(v["matricule"])
            self.assertIsNone(w.revision_ouverte)
            self.assertEqual(w.champs["naissance"].text(),"26-07-1990")
            w.demander_description = lambda choix: "Test"
            for k, champ in w.champs.items():
                champ.setText(afficher_iso(v[k]) if isinstance(champ, ChampDate) else v[k])
            w.groupe.setCurrentIndex(w.groupe.findData("B1"))
            w.sous_groupe.setCurrentIndex(w.sous_groupe.findData("B1_ADMIN"))
            for p in v["periodes"]:
                w.ajouter_periode()
                i=w.periodes.rowCount()-1
                w.periodes.setItem(i,0,QTableWidgetItem(p["employeur"]))
                for j,k in ((1,"debut"),(2,"fin")):
                    w.periodes.cellWidget(i,j).setText(afficher_iso(p[k]))
            with patch.object(w,"message",side_effect=AssertionError("Message inattendu")):
                w.calculer()
                self.assertTrue(w.pdf_btn.isEnabled())
                self.assertGreater(w.carriere.rowCount(),0)
                self.assertEqual(w.onglets.currentIndex(),1)
                self.assertIn("Bases légales",w.conditions.toPlainText())
                self.assertTrue(w.sauver_btn.isEnabled())
                w.enregistrer()
                self.assertTrue(w.champs["matricule"].isReadOnly())
                self.assertFalse(w.sauver_btn.isEnabled())
                rev = w.revision_ouverte
                self.assertEqual(w.liste.table.rowCount(),1)
                with TemporaryDirectory() as tmp:
                    for format, btn in (("pdf",w.pdf_btn),("xlsx",w.xlsx_btn)):
                        path=Path(tmp)/("test."+format)
                        with patch.object(QFileDialog,"getSaveFileName",return_value=(str(path),"")):
                            btn.trigger()
                        self.assertTrue(path.is_file())
                        self.assertGreater(path.stat().st_size,1000)
                w.effacer()
                with patch("desktop.__main__.simuler",side_effect=AssertionError("Pas de recalcul à l'ouverture")):
                    w.ouvrir_dossier(v["matricule"],rev)
                self.assertEqual(w.champs["nom"].text(),"Exemple")
                self.assertEqual(w.champs["prenom"].text(),"Élodie")
                self.assertEqual(w.champs["matricule"].text(),"0000000000001")
                self.assertIsNotNone(w.archive)
                self.assertTrue(w.pdf_btn.isEnabled())
                self.assertFalse(w.sauver_btn.isEnabled())
                self.assertIn("href=",w.conditions.toHtml())
                with patch("desktop.conditions.QDesktopServices.openUrl") as lien:
                    w.conditions.ouvrir_lien(QUrl("https://data.legilux.public.lu/test"))
                    w.conditions.ouvrir_lien(QUrl("file:///tmp/test"))
                    self.assertEqual(lien.call_count,1)
                w.reduction.setValue(3)
                w.calculer()
                with patch.object(w,"choisir_enregistrement",return_value=None):
                    w.enregistrer()
                self.assertEqual(len(w.base.revisions(v["matricule"])),1)
                with patch.object(w,"choisir_enregistrement",return_value="nouvelle"):
                    w.enregistrer()
                rev2 = w.revision_ouverte
                self.assertNotEqual(rev,rev2)
                w.reduction.setValue(6)
                w.calculer()
                with patch.object(w,"choisir_enregistrement",return_value="remplacer"):
                    w.enregistrer()
                self.assertEqual(w.revision_ouverte,rev2)
                self.assertEqual(w.base.ouvrir(v["matricule"],rev2)["entrees"]["reduction"],"6")
                self.assertEqual(w.revisions.currentData(),rev2)
                self.assertEqual(w.revisions.count(),2)
                w.onglets.setCurrentIndex(0)
                w.revisions.setCurrentIndex(w.revisions.findData(rev))
                self.assertEqual(w.revision_ouverte,rev)
                self.assertEqual(w.onglets.currentIndex(),0)
                self.assertEqual(w.reduction.value(),0)
                w.reduction.setValue(2)
                with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.No):
                    w.revisions.setCurrentIndex(w.revisions.findData(rev2))
                self.assertEqual(w.revision_ouverte,rev)
                self.assertEqual(w.revisions.currentData(),rev)
                self.assertEqual(w.reduction.value(),2)
                with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):
                    w.revisions.setCurrentIndex(w.revisions.findData(rev2))
                self.assertEqual(w.revision_ouverte,rev2)
                self.assertEqual(w.reduction.value(),6)
                w.onglets.setCurrentIndex(1)
                w.revisions.setCurrentIndex(w.revisions.findData(rev))
                self.assertEqual(w.onglets.currentIndex(),1)
                w.liste.table.selectRow(0)
                w.liste.ouvrir_selection()
                self.assertEqual(w.revision_ouverte,rev2)
                self.assertEqual(w.onglets.currentIndex(),0)
                self.assertTrue(w.supprimer_revision_action.isEnabled())
                self.assertEqual([a.text() for a in w.menuBar().actions()],["Dossier et révisions","Exporter"])
                with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.No):
                    w.supprimer_revision(v["matricule"],rev2)
                self.assertEqual(len(w.base.revisions(v["matricule"])),2)
                with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):
                    w.supprimer_revision(v["matricule"],rev2)
                self.assertEqual(len(w.base.revisions(v["matricule"])),1)
                self.assertTrue(w.supprimer_revision_action.isEnabled())
                self.assertEqual(w.revisions.currentData(),rev)
                self.assertEqual(w.revision_ouverte,rev)
                w.ouvrir_dossier(v["matricule"],rev)
                w.demander_description = lambda choix: "Description corrigée"
                w.renommer_revision()
                self.assertIn("Description corrigée",w.revisions.currentText())
                with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):
                    w.supprimer_revision(v["matricule"],rev)
                self.assertEqual(w.dossier_ouvert,v["matricule"])
                self.assertIsNone(w.revision_ouverte)
                self.assertFalse(w.supprimer_revision_action.isEnabled())
                self.assertTrue(w.calculer_btn.isEnabled())
                w.champs["nom"].setText("Autre simulation")
                self.assertFalse(w.pdf_btn.isEnabled())
                self.assertIsNone(w.simulation)
                self.assertEqual(w.carriere.rowCount(),0)
                w.effacer()
                self.assertEqual(w.champs["nom"].text(),"")
                self.assertEqual(w.periodes.rowCount(),0)
                self.assertFalse(w.xlsx_btn.isEnabled())
        finally:
            w.close()

    def test_saisie_dates_et_bonification(self):
        w = Fenetre()
        try:
            naissance = w.champs["naissance"]
            entree = w.champs["nomination_provisoire"]
            self.assertEqual(entree.placeholderText(),"JJ-MM-AAAA")
            naissance.setText("26071990")
            self.assertEqual(naissance.text(),"26-07-1990")
            for k in ("matricule","nom","prenom"):
                w.champs[k].setText(donnees()[k])
            w.enregistrer_personne()
            QTest.keyClicks(entree,"01012020")
            self.assertEqual(entree.text(),"01-01-2020")
            self.assertEqual(w.valeurs()["nomination_provisoire"],"2020-01-01")
            self.assertIn("01-01-2022",w.periode_auto.text())
            w.duree.setCurrentIndex(1)
            self.assertIn("01-01-2023",w.periode_auto.text())
            w.reduction.setValue(6)
            self.assertIn("01-07-2022",w.periode_auto.text())
            self.assertIn("2 a. 6 m.",w.periode_auto.text())
            entree.setText("31022020")
            self.assertTrue(entree.property("invalide"))
            self.assertIn("Fin : —",w.periode_auto.text())
            entree.setText("15012020")
            self.assertTrue(entree.property("invalide"))
            self.assertIn("premier jour",entree.toolTip())
            entree.setText("2020-01-01")
            self.assertTrue(entree.property("invalide"))
            entree.setText("01012020")
            self.assertFalse(entree.property("invalide"))
            w.ajouter_periode()
            a,b = w.periodes.cellWidget(0,1),w.periodes.cellWidget(0,2)
            self.assertEqual(a.placeholderText(),"JJ-MM-AAAA")
            self.assertGreaterEqual(a.minimumHeight(),30)
            self.assertGreaterEqual(w.periodes.rowHeight(0),40)
            a.setText("29022016")
            b.setText("28022016")
            self.assertEqual(a.iso(),"2016-02-29")
            self.assertTrue(b.property("invalide"))
            self.assertIn("précéder",b.toolTip())
            b.setText("01032016")
            self.assertFalse(b.property("invalide"))
            a.setText("29022019")
            self.assertTrue(a.property("invalide"))
            w.statut.setCurrentIndex(1)
            self.assertFalse(w.duree.isEnabled())
            self.assertIn("Période d’initiation",w.periode_auto.text())
            self.assertIn("01-07-2021",w.periode_auto.text())
            w.effacer()
            self.assertEqual(w.periodes.rowCount(),0)
            self.assertIn("Fin : —",w.periode_auto.text())
            self.assertFalse(w.erreurs_live.isVisible())
        finally:
            w.close()


if __name__ == "__main__":
    unittest.main()
