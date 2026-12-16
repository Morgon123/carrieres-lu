"""Interface Qt Widgets. Aucun serveur ni navigateur embarqué."""
from pathlib import Path
from datetime import date
import sys
from PySide6.QtCore import Qt, QSaveFile, QIODevice, QTimer
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QGroupBox, QLabel, QLineEdit, QComboBox, QSpinBox, QCheckBox, QPushButton,
    QTabWidget, QScrollArea, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QPlainTextEdit, QMessageBox, QFileDialog,
)
from app.engine.calcul import Referentiel, ErreurCalcul, ajouter_mois
from app.validation_formulaire import erreurs_formulaire
from app.terminologie import termes, AVERTISSEMENT, cycle_management_public
from app.bases_legales import NOTE_BASES
from desktop.service import groupes_statut, valeurs_initiales, simuler
from desktop.widgets import ChampDate, style_application

PLAIN = Qt.TextFormat.PlainText


def date_fr(d):
    return f"{d.day:02d}-{d.month:02d}-{d.year:04d}"


class Fenetre(QMainWindow):
    def __init__(self):
        super().__init__()
        self.ref = Referentiel()
        self.groupes = groupes_statut(self.ref)
        self.simulation = None
        self.setWindowTitle("Carrières LU Desktop — prototype 0.1.1")
        self.resize(1120, 800)
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        titre = QLabel("Carrières LU   |   Édition locale")
        titre.setObjectName("marque")
        layout.addWidget(titre)
        avertissement = QLabel(AVERTISSEMENT + "\nCalcul et export sur cet appareil. Aucun envoi de dossier par l'application.")
        avertissement.setTextFormat(PLAIN)
        avertissement.setWordWrap(True)
        avertissement.setStyleSheet("padding: 9px; color: #8b2525; background: #fdf0ee; border: 1px solid #e3b2ac;")
        layout.addWidget(avertissement)
        self.onglets = QTabWidget()
        layout.addWidget(self.onglets, 1)
        self.champs = {}
        self.saisie()
        self.resultats()
        self.conditions = QPlainTextEdit()
        self.conditions.setReadOnly(True)
        self.onglets.addTab(self.conditions, "Conditions et bases légales")
        boutons = QHBoxLayout()
        nouveau = QPushButton("Nouveau dossier")
        nouveau.clicked.connect(self.effacer)
        boutons.addWidget(nouveau)
        boutons.addStretch()
        self.calculer_btn = QPushButton("Calculer la carrière")
        self.calculer_btn.setObjectName("primaire")
        self.calculer_btn.clicked.connect(self.calculer)
        boutons.addWidget(self.calculer_btn)
        self.pdf_btn = QPushButton("Exporter vers PDF")
        self.xlsx_btn = QPushButton("Exporter vers Excel")
        self.pdf_btn.clicked.connect(lambda: self.exporter("pdf"))
        self.xlsx_btn.clicked.connect(lambda: self.exporter("xlsx"))
        boutons.addWidget(self.pdf_btn)
        boutons.addWidget(self.xlsx_btn)
        layout.addLayout(boutons)
        self.erreurs_live = QLabel("")
        self.erreurs_live.setObjectName("erreurs")
        self.erreurs_live.setTextFormat(PLAIN)
        self.erreurs_live.setWordWrap(True)
        self.erreurs_live.hide()
        layout.addWidget(self.erreurs_live)
        self.statusBar().showMessage("Données en mémoire uniquement, sauf export demandé.")
        self.changer_statut()
        self.invalider()

    def champ_texte(self, cle, date=False):
        w = ChampDate() if date else QLineEdit()
        if not date:
            w.setMaxLength(200)
        w.textChanged.connect(self.invalider)
        self.champs[cle] = w
        return w

    def saisie(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        contenu = QWidget()
        contenu.setObjectName("contenu")
        v = QVBoxLayout(contenu)
        v.setSpacing(14)
        scroll.setWidget(contenu)
        self.onglets.addTab(scroll, "Situation individuelle")
        identite = QGroupBox("Situation individuelle")
        f = QFormLayout(identite)
        f.addRow("Nom et prénom (facultatif)", self.champ_texte("nom"))
        f.addRow("Date de naissance *", self.champ_texte("naissance", True))
        self.statut = QComboBox()
        self.statut.addItem("Fonctionnaire communal", "FONCTIONNAIRE")
        self.statut.addItem("Employé communal", "EMPLOYE")
        f.addRow("Statut", self.statut)
        self.groupe = QComboBox()
        self.sous_groupe = QComboBox()
        self.label_groupe = QLabel("Groupe de traitement *")
        self.label_sous = QLabel("Sous-groupe de traitement *")
        f.addRow(self.label_groupe, self.groupe)
        f.addRow(self.label_sous, self.sous_groupe)
        v.addWidget(identite)
        stage = QGroupBox("Service provisoire / Période d'initiation")
        f = QFormLayout(stage)
        self.label_entree = QLabel("Nomination provisoire *")
        f.addRow(self.label_entree, self.champ_texte("nomination_provisoire", True))
        self.duree = QComboBox()
        self.duree.addItems(["24", "36"])
        self.duree.currentIndexChanged.connect(self.invalider)
        f.addRow("Durée normale (mois)", self.duree)
        self.reduction = QSpinBox()
        self.reduction.setRange(0, 12)
        self.reduction.valueChanged.connect(self.invalider)
        f.addRow("Réduction (mois)", self.reduction)
        v.addWidget(stage)
        box = QGroupBox("Bonification d'ancienneté — périodes antérieures")
        lay = QVBoxLayout(box)
        aide_dates = QLabel("Dates : JJ-MM-AAAA (ex. 01012020 devient 01-01-2020). La période automatique ci-dessous est incluse dans la bonification.")
        aide_dates.setWordWrap(True)
        lay.addWidget(aide_dates)
        self.periodes = QTableWidget(0, 3)
        self.periodes.setHorizontalHeaderLabels(["Employeur (facultatif)", "Début * (JJ-MM-AAAA)", "Fin * (JJ-MM-AAAA)"])
        self.periodes.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.periodes.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.periodes.setMinimumHeight(155)
        self.periodes.verticalHeader().setDefaultSectionSize(38)
        self.periodes.itemChanged.connect(self.invalider)
        lay.addWidget(self.periodes)
        row = QHBoxLayout()
        ajouter = QPushButton("Ajouter une période")
        ajouter.clicked.connect(self.ajouter_periode)
        supprimer = QPushButton("Supprimer la sélection")
        supprimer.clicked.connect(self.supprimer_periodes)
        row.addWidget(ajouter)
        row.addWidget(supprimer)
        row.addStretch()
        lay.addLayout(row)
        self.periode_auto = QLabel("")
        self.periode_auto.setObjectName("apercu")
        self.periode_auto.setTextFormat(PLAIN)
        self.periode_auto.setWordWrap(True)
        lay.addWidget(self.periode_auto)
        v.addWidget(box)
        exam = QGroupBox("Examens et formations")
        f = QFormLayout(exam)
        self.label_examen = QLabel("Examen de promotion")
        f.addRow(self.label_examen, self.champ_texte("examen", True))
        self.non_reussi = QCheckBox("Examen non réussi / non présenté")
        self.non_reussi.toggled.connect(self.invalider)
        f.addRow("", self.non_reussi)
        f.addRow("Deuxième examen (transport)", self.champ_texte("examen_2", True))
        self.label_formation = QLabel("Formation 12 jours")
        f.addRow(self.label_formation, self.champ_texte("formation_12", True))
        f.addRow("Formation 30 jours", self.champ_texte("formation_30", True))
        aide = QLabel("Date vide : condition présumée remplie à la première date utile, sauf deuxième examen des agents de transport.")
        aide.setWordWrap(True)
        f.addRow(aide)
        v.addWidget(exam)
        v.addStretch()
        self.statut.currentIndexChanged.connect(self.changer_statut)
        self.groupe.currentIndexChanged.connect(self.changer_groupe)
        self.sous_groupe.currentIndexChanged.connect(self.changer_sous_groupe)

    def resultats(self):
        w = QWidget()
        l = QVBoxLayout(w)
        self.resume = QLabel("Aucun calcul.")
        self.resume.setTextFormat(PLAIN)
        self.resume.setWordWrap(True)
        l.addWidget(self.resume)
        self.retenues = QTableWidget(0, 7)
        self.retenues.setHorizontalHeaderLabels(["Employeur", "Début", "Début retenu", "Fin", "Fin retenue", "Années", "Mois"])
        self.retenues.setMaximumHeight(210)
        self.carriere = QTableWidget(0, 6)
        self.carriere.setHorizontalHeaderLabels(["Date", "Gr./Éch.", "Échéance", "Points", "Primes", "Remarques"])
        for table in (self.retenues, self.carriere):
            table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            table.setAlternatingRowColors(True)
            table.setWordWrap(True)
            table.verticalHeader().setVisible(False)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            table.horizontalHeader().setMinimumSectionSize(56)
            # Les dates et valeurs numériques s’ajustent au contenu ; les textes
            # longs occupent l’espace restant et passent à la ligne.
            col_texte = 0 if table is self.retenues else 5
            table.horizontalHeader().setSectionResizeMode(col_texte, QHeaderView.ResizeMode.Stretch)
            table.horizontalHeader().sectionResized.connect(lambda *_args, t=table: QTimer.singleShot(0, t.resizeRowsToContents))
            l.addWidget(table)
        self.onglets.addTab(w, "Résultat")

    def changer_statut(self):
        employe = self.statut.currentData() == "EMPLOYE"
        t = termes(employe)
        self.label_groupe.setText(t["groupe"] + " *")
        self.label_sous.setText(t["sous_groupe"] + " *")
        self.label_entree.setText(t["entree"] + " *")
        self.label_examen.setText(t["examen"])
        self.duree.setCurrentIndex(0)
        self.duree.setEnabled(not employe)
        self.groupe.blockSignals(True)
        self.groupe.clear()
        self.groupe.addItem("Sélectionner", "")
        for groupe in self.groupes[self.statut.currentData()]:
            self.groupe.addItem(groupe, groupe)
        self.groupe.blockSignals(False)
        self.changer_groupe()

    def changer_groupe(self):
        self.sous_groupe.blockSignals(True)
        self.sous_groupe.clear()
        self.sous_groupe.addItem("Sélectionner", "")
        for option in self.groupes[self.statut.currentData()].get(self.groupe.currentData(), []):
            self.sous_groupe.addItem(option["libelle"], option["id"])
        self.sous_groupe.blockSignals(False)
        self.changer_sous_groupe()

    def changer_sous_groupe(self):
        sg = self.sous_groupe.currentData() or ""
        self.label_formation.setText("Cycle de management public" if cycle_management_public(sg) else "Formation 12 jours")
        examen = not (self.statut.currentData() == "EMPLOYE" and sg.endswith("_ENSEIGNEMENT"))
        self.champs["examen"].setEnabled(examen)
        self.non_reussi.setEnabled(examen)
        if not examen:
            self.champs["examen"].clear()
            self.non_reussi.setChecked(False)
        transport = sg == "C2bis_TRANSPORT"
        self.champs["examen_2"].setEnabled(transport)
        if not transport:
            self.champs["examen_2"].clear()
        self.invalider()

    def ajouter_periode(self):
        if self.periodes.rowCount() >= 100:
            return
        i = self.periodes.rowCount()
        self.periodes.insertRow(i)
        self.periodes.setItem(i, 0, QTableWidgetItem(""))
        for j in (1, 2):
            w = ChampDate()
            self.periodes.setCellWidget(i, j, w)
            w.textChanged.connect(self.invalider)
        self.invalider()

    def supprimer_periodes(self):
        for i in sorted({x.row() for x in self.periodes.selectedIndexes()}, reverse=True):
            self.periodes.removeRow(i)
        self.invalider()

    def valeurs(self):
        v = valeurs_initiales()
        v.update({k:(w.iso() if isinstance(w, ChampDate) else w.text().strip()) for k,w in self.champs.items()})
        v.update(statut=self.statut.currentData(), groupe=self.groupe.currentData() or "",
                 sous_groupe_id=self.sous_groupe.currentData() or "",
                 duree_service=self.duree.currentText(), reduction=str(self.reduction.value()),
                 examen_non_reussi=self.non_reussi.isChecked())
        for i in range(self.periodes.rowCount()):
            v["periodes"].append(dict(employeur=self.periodes.item(i,0).text().strip() if self.periodes.item(i,0) else "",
                                      debut=self.periodes.cellWidget(i,1).iso() if self.periodes.cellWidget(i,1) else "",
                                      fin=self.periodes.cellWidget(i,2).iso() if self.periodes.cellWidget(i,2) else ""))
        return v

    def invalider(self):
        self.simulation = None
        if hasattr(self, "pdf_btn"):
            self.pdf_btn.setEnabled(False)
            self.xlsx_btn.setEnabled(False)
            self.resume.setText("Calcul à effectuer ou à renouveler.")
            self.retenues.setRowCount(0)
            self.carriere.setRowCount(0)
            self.conditions.clear()
            self.actualiser_saisie()

    def actualiser_saisie(self):
        """Contrôles civils et de cohérence pendant la saisie, sans lancer le calcul."""
        if not hasattr(self, "erreurs_live"):
            return
        v = self.valeurs()
        erreurs = erreurs_formulaire(v, self.groupes)
        visibles = []
        dates = [(k,w) for k,w in self.champs.items() if isinstance(w, ChampDate)]
        for i in range(self.periodes.rowCount()):
            for j, cle in ((1,"debut"),(2,"fin")):
                w = self.periodes.cellWidget(i,j)
                if w is not None:
                    dates.append((f"{cle}_{i+1}", w))
        for cle, w in dates:
            messages = erreurs.get(cle, []) if w.isEnabled() and w.text().strip() else []
            w.erreur("\n".join(messages))
            visibles.extend(messages)
        self.erreurs_live.setText("\n".join(visibles[:3]) + (f"\n… {len(visibles)-3} autre(s) erreur(s) ; voir les champs." if len(visibles)>3 else ""))
        self.erreurs_live.setVisible(bool(visibles))
        t = termes(v["statut"] == "EMPLOYE")
        prefixe = t["periode"] + " (automatique)"
        try:
            debut = date.fromisoformat(v["nomination_provisoire"])
            if "nomination_provisoire" in erreurs or debut.day != 1:
                raise ValueError()
            mois = int(v["duree_service"]) - int(v["reduction"])
            fin = ajouter_mois(debut, mois)
            self.periode_auto.setText(f"{prefixe}  |  Début : {date_fr(debut)}  |  Fin : {date_fr(fin)}  |  {mois//12} a. {mois%12} m.")
        except (ValueError, OverflowError):
            self.periode_auto.setText(prefixe + "  |  Début : —  |  Fin : —  |  Renseignez une date d’entrée valide.")

    def effacer(self):
        for w in self.champs.values():
            w.clear()
        self.periodes.setRowCount(0)
        self.statut.setCurrentIndex(0)
        self.changer_statut()
        self.reduction.setValue(0)
        self.non_reussi.setChecked(False)
        self.invalider()
        self.onglets.setCurrentIndex(0)

    @staticmethod
    def remplir(table, lignes):
        lignes = list(lignes)
        table.setRowCount(len(lignes))
        for i, ligne in enumerate(lignes):
            for j, valeur in enumerate(ligne):
                item = QTableWidgetItem(str(valeur))
                if (table.columnCount() == 6 and j in (1,3,4)) or (table.columnCount() == 7 and j in (5,6)):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                table.setItem(i, j, item)
        col_texte = 0 if table.columnCount() == 7 else 5
        for col in range(table.columnCount()):
            if col != col_texte:
                table.resizeColumnToContents(col)
        table.horizontalHeader().setSectionResizeMode(col_texte, QHeaderView.ResizeMode.Stretch)
        table.resizeRowsToContents()

    def message(self, titre, texte):
        box = QMessageBox(self)
        box.setWindowTitle(titre)
        box.setTextFormat(PLAIN)
        box.setText(texte)
        box.exec()

    def calculer(self):
        self.invalider()
        try:
            s = simuler(self.valeurs(), self.ref)
            d, r = s.dossier, s.resultat
            t = termes(d.est_employe, d.sous_groupe_id)
            self.remplir(self.retenues, ((p.periode.employeur, date_fr(p.periode.debut),
                date_fr(p.debut_retenu), date_fr(p.periode.fin), date_fr(p.fin_retenue),
                p.mois//12, p.mois%12) for p in r.periodes))
            self.remplir(self.carriere, s.lignes())
            self.resume.setText(f"{d.nom} — {t['fiche']}\n{t['debut']} : {date_fr(r.nomination_definitive)}  |  "
                f"Bonification : {r.bonification_mois//12} a. {r.bonification_mois%12} m.  |  "
                f"Départ fictif : {date_fr(r.debut_fictif)}\n{s.fin()}")
            texte = ["Conditions et hypothèses", *s.hypotheses(), t["reference_55"],
                     "Autres accessoires exclus.", "", "Bases légales", NOTE_BASES]
            for rubrique in s.bases():
                texte.append(rubrique.titre)
                for reference in rubrique.references:
                    texte.append(f"{reference.libelle} — {reference.url}")
                if rubrique.note:
                    texte.append(rubrique.note)
            self.conditions.setPlainText("\n".join(texte))
            self.simulation = s
            self.pdf_btn.setEnabled(True)
            self.xlsx_btn.setEnabled(True)
            self.onglets.setCurrentIndex(1)
        except ErreurCalcul as exc:
            self.message("Calcul impossible", str(exc))
        except Exception:
            self.message("Calcul impossible", "Erreur interne. Aucune donnée n'a été journalisée.")

    def exporter(self, format):
        if self.simulation is None:
            return
        t = termes(self.simulation.dossier.est_employe, self.simulation.dossier.sous_groupe_id)
        chemin, _ = QFileDialog.getSaveFileName(self, "Enregistrer la fiche", t["fichier"] + "." + format,
                                                f"Document {format.upper()} (*.{format})")
        if not chemin:
            return
        if Path(chemin).suffix.lower() != "." + format:
            # Ne jamais ajouter une extension après la confirmation d'écrasement.
            self.message("Extension incorrecte", "Choisissez un fichier avec l'extension ." + format)
            return
        try:
            donnees = self.simulation.exporter(format)
            fichier = QSaveFile(chemin)
            if not fichier.open(QIODevice.OpenModeFlag.WriteOnly):
                raise OSError()
            if fichier.write(donnees) != len(donnees):
                fichier.cancelWriting()
                raise OSError()
            if not fichier.commit():
                raise OSError()
            self.statusBar().showMessage("Document enregistré.", 5000)
        except ErreurCalcul as exc:
            self.message("Export impossible", str(exc))
        except Exception:
            self.message("Export impossible", "Le document n'a pas pu être enregistré.")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Carrières LU Desktop")
    style_application(app)
    fenetre = Fenetre()
    fenetre.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
