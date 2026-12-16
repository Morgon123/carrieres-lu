"""Interface Qt Widgets. Aucun serveur ni navigateur embarqué."""
from pathlib import Path
from datetime import date
import sys
from PySide6.QtCore import Qt, QSaveFile, QIODevice, QTimer, QStandardPaths, QSignalBlocker
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QGroupBox, QLabel, QLineEdit, QComboBox, QSpinBox, QCheckBox, QPushButton,
    QTabWidget, QScrollArea, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QPlainTextEdit, QMessageBox, QFileDialog, QInputDialog,
)
from app.engine.calcul import Referentiel, ErreurCalcul, ajouter_mois
from app.validation_formulaire import erreurs_formulaire
from app.terminologie import termes, AVERTISSEMENT, cycle_management_public
from app.bases_legales import NOTE_BASES
from desktop.service import groupes_statut, valeurs_initiales, simuler, identite_valide, resultat_serialise
from desktop.base_dossiers import BaseDossiers, ErreurBase, IDENTITE, identite_personne
from desktop.liste_dossiers import ListeDossiers
from desktop.widgets import afficher_iso
from desktop.widgets import ChampDate, style_application
from desktop.conditions import ConditionsBrowser, conditions_html

PLAIN = Qt.TextFormat.PlainText


def date_fr(d):
    return f"{d.day:02d}-{d.month:02d}-{d.year:04d}"


class Fenetre(QMainWindow):
    def __init__(self, base=None):
        super().__init__()
        self.base = base if base is not None else BaseDossiers(":memory:")
        self.dossier_ouvert = None
        self.revision_ouverte = None
        self.archive = None
        self.etat_initial = None
        self.sections_carriere = []
        self.ref = Referentiel()
        self.groupes = groupes_statut(self.ref)
        self.simulation = None
        self.setWindowTitle("Carrières LU Desktop — prototype 0.3")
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
        barre = QHBoxLayout()
        self.identite_active = QLabel("Nouveau dossier")
        self.identite_active.setTextFormat(PLAIN)
        self.identite_active.setObjectName("identiteActive")
        barre.addWidget(self.identite_active,1)
        barre.addWidget(QLabel("Révision :"))
        self.revisions = QComboBox()
        self.revisions.setMinimumContentsLength(26)
        self.revisions.setMaximumWidth(460)
        self.revisions.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.revisions.currentIndexChanged.connect(self.changer_revision)
        barre.addWidget(self.revisions)
        layout.addLayout(barre)
        self.onglets = QTabWidget()
        layout.addWidget(self.onglets, 1)
        self.champs = {}
        self.saisie()
        self.resultats()
        self.conditions = ConditionsBrowser()
        self.conditions.setReadOnly(True)
        self.onglets.addTab(self.conditions, "Conditions et bases légales")
        self.liste = ListeDossiers(self.base, self.charger_personne, self.supprimer_dossier, self.message)
        self.onglets.addTab(self.liste, "Dossiers enregistrés")
        boutons = QHBoxLayout()
        nouveau = QPushButton("Nouveau dossier")
        nouveau.clicked.connect(self.nouveau_dossier)
        boutons.addWidget(nouveau)
        self.calculer_btn = QPushButton("Calculer la carrière")
        self.calculer_btn.setObjectName("primaire")
        self.calculer_btn.clicked.connect(self.calculer)
        boutons.addWidget(self.calculer_btn)
        boutons.addStretch()
        self.creer_menus()
        layout.addLayout(boutons)
        self.erreurs_live = QLabel("")
        self.erreurs_live.setObjectName("erreurs")
        self.erreurs_live.setTextFormat(PLAIN)
        self.erreurs_live.setWordWrap(True)
        self.erreurs_live.hide()
        layout.addWidget(self.erreurs_live)
        self.statusBar().showMessage("Enregistrement local explicite — base non chiffrée. Données fictives uniquement pour ce prototype.")
        self.changer_statut()
        self.invalider()
        self.etat_initial = self.valeurs()
        self.actualiser_revisions()

    def creer_menus(self):
        menu = self.menuBar().addMenu("Dossier et révisions")
        self.personne_action = menu.addAction("Enregistrer la personne")
        self.personne_action.setShortcut("Ctrl+Shift+S")
        self.personne_action.triggered.connect(self.enregistrer_personne)
        menu.addSeparator()
        self.sauver_btn = menu.addAction("Enregistrer la carrière…")
        self.sauver_btn.setShortcut("Ctrl+S")
        self.sauver_btn.triggered.connect(self.enregistrer)
        self.charger_action = menu.addAction("Ouvrir un dossier…")
        self.charger_action.setShortcut("Ctrl+O")
        self.charger_action.triggered.connect(lambda: self.onglets.setCurrentWidget(self.liste))
        self.recharger_action = menu.addAction("Recharger la révision sélectionnée")
        self.recharger_action.triggered.connect(self.recharger_revision)
        self.renommer_action = menu.addAction("Modifier la description de la révision…")
        self.renommer_action.triggered.connect(self.renommer_revision)
        menu.addSeparator()
        self.supprimer_revision_action = menu.addAction("Supprimer la révision sélectionnée…")
        self.supprimer_revision_action.triggered.connect(self.supprimer_revision_active)
        self.supprimer_dossier_action = menu.addAction("Supprimer le dossier ouvert…")
        self.supprimer_dossier_action.triggered.connect(self.supprimer_dossier_actif)
        export = self.menuBar().addMenu("Exporter")
        self.xlsx_btn = export.addAction("Exporter vers Excel…")
        self.pdf_btn = export.addAction("Exporter vers PDF…")
        self.xlsx_btn.triggered.connect(lambda: self.exporter("xlsx"))
        self.pdf_btn.triggered.connect(lambda: self.exporter("pdf"))

    def actualiser_revisions(self):
        with QSignalBlocker(self.revisions):
            self.revisions.clear()
            if self.dossier_ouvert is None:
                self.revisions.addItem("Aucune révision",None)
                self.identite_active.setText("Nouveau dossier")
            else:
                for r in self.base.revisions(self.dossier_ouvert):
                    libelle = f"R{r['numero']}" + (" — " + r["description"] if r["description"] else "")
                    libelle += f"  ({r['modifie_utc'][:16].replace('T',' ')} UTC)"
                    self.revisions.addItem(libelle,r["id"])
                    self.revisions.setItemData(self.revisions.count()-1,
                        f"Créée : {r['cree_utc']}\nModifiée : {r['modifie_utc']}",Qt.ItemDataRole.ToolTipRole)
                if self.revisions.count()==0:
                    self.revisions.addItem("Aucune carrière enregistrée",None)
                self.revisions.setCurrentIndex(self.revisions.findData(self.revision_ouverte))
                v = self.valeurs()
                self.identite_active.setText(f"{v['nom']} {v['prenom']} — {self.dossier_ouvert}" +
                    ("  •  Modifications en cours" if self.etat_initial is not None and v != self.etat_initial else ""))
            self.revisions.setEnabled(self.revision_ouverte is not None)
        ouvert = self.revision_ouverte is not None
        self.recharger_action.setEnabled(ouvert)
        self.supprimer_revision_action.setEnabled(ouvert)
        self.renommer_action.setEnabled(ouvert)
        self.actualiser_etat_personne()
        self.supprimer_dossier_action.setEnabled(self.dossier_ouvert is not None)

    def actualiser_etat_personne(self):
        ouverte = self.dossier_ouvert is not None
        self.personne_btn.setEnabled(not ouverte)
        self.personne_action.setEnabled(not ouverte)
        self.calculer_btn.setEnabled(ouverte)
        for cle in IDENTITE:
            self.champs[cle].setReadOnly(ouverte)
        for section in self.sections_carriere:
            section.setEnabled(ouverte)

    def appliquer_identite(self,p):
        for cle in IDENTITE:
            w = self.champs[cle]
            w.setText(afficher_iso(p[cle]) if isinstance(w,ChampDate) else p[cle])

    def enregistrer_personne(self):
        if self.dossier_ouvert is not None:
            return
        try:
            p = self.base.creer_personne(self.valeurs())
            self.appliquer_identite(p)
            self.dossier_ouvert = p["matricule"]
            self.revision_ouverte = None
            self.etat_initial = dict(valeurs_initiales(), **p)
            self.liste.actualiser()
            self.actualiser_revisions()
            self.actualiser_saisie()
            self.statusBar().showMessage("Personne enregistrée. Renseignez maintenant sa carrière.",6000)
        except (ErreurBase,ErreurCalcul) as exc:
            self.message("Enregistrement de la personne impossible",str(exc))
        except Exception:
            self.message("Enregistrement de la personne impossible","La base locale n’a pas pu être mise à jour.")

    def ouvrir_personne_sans_carriere(self,matricule,*,confirmer=True):
        if confirmer and not self.confirme_perte():
            return
        p = self.base.personne(matricule)
        self.effacer()
        self.appliquer_identite(p)
        self.dossier_ouvert = matricule
        self.etat_initial = self.valeurs()
        self.actualiser_revisions()
        self.actualiser_saisie()
        self.statusBar().showMessage("Personne chargée — aucune carrière enregistrée.")

    def numero_revision(self, matricule=None, revision=None):
        matricule = matricule if matricule is not None else self.dossier_ouvert
        revision = revision if revision is not None else self.revision_ouverte
        return next((r["numero"] for r in self.base.revisions(matricule) if r["id"]==revision),"—")

    def demander_description(self, choix):
        description = ""
        if choix=="remplacer":
            description = next((r["description"] for r in self.base.revisions(self.dossier_ouvert)
                                if r["id"]==self.revision_ouverte),"")
        texte, ok = QInputDialog.getText(self,"Description de la révision",
                      "Description (facultative, 200 caractères maximum) :",text=description)
        return texte if ok else None

    def renommer_revision(self):
        if self.revision_ouverte is None:
            return
        try:
            description = self.demander_description("remplacer")
            if description is None:
                return
            self.base.renommer_revision(self.dossier_ouvert,self.revision_ouverte,description)
            self.actualiser_revisions()
        except ErreurBase as exc:
            self.message("Description invalide",str(exc))
        except Exception:
            self.message("Modification impossible","La base locale n’a pas pu être mise à jour.")

    def charger_personne(self, matricule):
        try:
            revisions = self.base.revisions(matricule)
            if revisions:
                self.ouvrir_dossier(matricule,revisions[0]["id"],onglet=0)
            else:
                self.ouvrir_personne_sans_carriere(matricule)
        except Exception:
            self.message("Ouverture impossible", "Impossible de lire les révisions du dossier.")

    def changer_revision(self, index):
        revision = self.revisions.itemData(index) if index>=0 else None
        if revision is None or revision == self.revision_ouverte or self.dossier_ouvert is None:
            return
        self.ouvrir_dossier(self.dossier_ouvert,revision,onglet=self.onglets.currentIndex())
        # En cas d’annulation ou d’échec, restaurer la sélection réellement ouverte.
        self.actualiser_revisions()

    def recharger_revision(self):
        if self.revision_ouverte is not None:
            self.ouvrir_dossier(self.dossier_ouvert,self.revision_ouverte,onglet=self.onglets.currentIndex())

    def supprimer_revision_active(self):
        if self.revision_ouverte is not None:
            self.supprimer_revision(self.dossier_ouvert,self.revision_ouverte)

    def supprimer_dossier_actif(self):
        if self.dossier_ouvert is not None:
            self.supprimer_dossier(self.dossier_ouvert)

    def champ_texte(self, cle, date=False):
        w = ChampDate() if date else QLineEdit()
        if not date:
            w.setMaxLength(32 if cle == "matricule" else 200)
        w.setMaximumWidth(145 if date else 185 if cle == "matricule" else 400)
        w.textChanged.connect(self.invalider)
        self.champs[cle] = w
        return w

    def saisie(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        contenu = QWidget()
        contenu.setObjectName("contenu")
        v = QVBoxLayout(contenu)
        v.setSpacing(8)
        scroll.setWidget(contenu)
        self.onglets.addTab(scroll, "Situation individuelle")
        identite = QGroupBox("Personne")
        f = QFormLayout(identite)
        matricule = self.champ_texte("matricule")
        matricule.setPlaceholderText("13 chiffres")
        matricule.setAccessibleDescription("Matricule obligatoire : 13 chiffres.")
        f.addRow("Matricule *", matricule)
        f.addRow("Nom *", self.champ_texte("nom"))
        f.addRow("Prénom *", self.champ_texte("prenom"))
        f.addRow("Date de naissance *", self.champ_texte("naissance", True))
        self.personne_btn = QPushButton("Enregistrer la personne")
        self.personne_btn.clicked.connect(self.enregistrer_personne)
        f.addRow("",self.personne_btn)
        v.addWidget(identite)
        classement = QGroupBox("Situation administrative")
        f = QFormLayout(classement)
        self.sections_carriere.append(classement)
        self.statut = QComboBox()
        self.statut.setMaximumWidth(400)
        self.statut.addItem("Fonctionnaire communal", "FONCTIONNAIRE")
        self.statut.addItem("Employé communal", "EMPLOYE")
        f.addRow("Statut", self.statut)
        self.groupe = QComboBox()
        self.groupe.setMaximumWidth(145)
        self.sous_groupe = QComboBox()
        self.sous_groupe.setMaximumWidth(400)
        self.label_groupe = QLabel("Groupe de traitement *")
        self.label_sous = QLabel("Sous-groupe de traitement *")
        f.addRow(self.label_groupe, self.groupe)
        f.addRow(self.label_sous, self.sous_groupe)
        v.addWidget(classement)
        stage = QGroupBox("Service provisoire / Période d'initiation")
        self.sections_carriere.append(stage)
        f = QFormLayout(stage)
        self.label_entree = QLabel("Nomination provisoire *")
        f.addRow(self.label_entree, self.champ_texte("nomination_provisoire", True))
        self.duree = QComboBox()
        self.duree.setMaximumWidth(100)
        self.duree.addItems(["24", "36"])
        self.duree.currentIndexChanged.connect(self.invalider)
        f.addRow("Durée normale (mois)", self.duree)
        self.reduction = QSpinBox()
        self.reduction.setMaximumWidth(100)
        self.reduction.setRange(0, 12)
        self.reduction.valueChanged.connect(self.invalider)
        f.addRow("Réduction (mois)", self.reduction)
        v.addWidget(stage)
        box = QGroupBox("Bonification d'ancienneté — périodes antérieures")
        self.sections_carriere.append(box)
        lay = QVBoxLayout(box)
        aide_dates = QLabel("Dates : JJ-MM-AAAA (ex. 01012020 devient 01-01-2020). La période automatique ci-dessous est incluse dans la bonification.")
        aide_dates.setWordWrap(True)
        lay.addWidget(aide_dates)
        self.periodes = QTableWidget(0, 3)
        self.periodes.setHorizontalHeaderLabels(["Employeur (facultatif)", "Début * (JJ-MM-AAAA)", "Fin * (JJ-MM-AAAA)"])
        self.periodes.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.periodes.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.periodes.setObjectName("periodes")
        self.periodes.setMinimumHeight(155)
        self.periodes.verticalHeader().setMinimumSectionSize(40)
        self.periodes.verticalHeader().setDefaultSectionSize(40)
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
        self.sections_carriere.append(exam)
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
            table.setObjectName("resultatsTable")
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
            w.setObjectName("datePeriode")
            w.setMinimumHeight(30)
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
        self.archive = None
        if hasattr(self, "pdf_btn"):
            self.pdf_btn.setEnabled(False)
            self.xlsx_btn.setEnabled(False)
            self.sauver_btn.setEnabled(False)
            self.resume.setText("Calcul à effectuer ou à renouveler.")
            self.retenues.setRowCount(0)
            self.carriere.setRowCount(0)
            self.conditions.clear()
            self.actualiser_saisie()
            if self.dossier_ouvert is not None:
                self.identite_active.setText(f"{self.valeurs()['nom']} {self.valeurs()['prenom']} — {self.dossier_ouvert}  •  Modifications en cours")

    def actualiser_saisie(self):
        """Contrôles civils et de cohérence pendant la saisie, sans lancer le calcul."""
        if not hasattr(self, "erreurs_live"):
            return
        v = self.valeurs()
        erreurs = erreurs_formulaire(v, self.groupes)
        import re
        identite_erreurs = {"matricule": "Matricule : exactement 13 chiffres obligatoires." if v["matricule"] and not re.fullmatch(r"[0-9]{13}",v["matricule"]) else "",
                            "nom": "Nom : 100 caractères maximum." if len(v["nom"])>100 else "",
                            "prenom": "Prénom : 100 caractères maximum." if len(v["prenom"])>100 else ""}
        if len(v["nom"])+len(v["prenom"])>199:
            identite_erreurs["prenom"] = "Nom et prénom : 199 caractères au total maximum."
        for cle, msg in identite_erreurs.items():
            w = self.champs[cle]
            w.setProperty("invalide",bool(msg))
            w.setToolTip(msg or ("13 chiffres obligatoires" if cle=="matricule" else "Champ obligatoire"))
            w.style().unpolish(w)
            w.style().polish(w)
        visibles = [m for m in identite_erreurs.values() if m]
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
        self.dossier_ouvert = None
        self.revision_ouverte = None
        for cle in IDENTITE:
            self.champs[cle].setReadOnly(False)
        for w in self.champs.values():
            w.clear()
        self.periodes.setRowCount(0)
        self.statut.setCurrentIndex(0)
        self.changer_statut()
        self.reduction.setValue(0)
        self.non_reussi.setChecked(False)
        self.invalider()
        self.onglets.setCurrentIndex(0)
        self.etat_initial = self.valeurs()
        self.actualiser_revisions()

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
        if self.dossier_ouvert is None:
            self.message("Personne non enregistrée","Enregistrez d’abord la personne.")
            return
        try:
            p = self.base.personne(self.dossier_ouvert)
            if identite_personne(self.valeurs()) != p:
                if QMessageBox.question(self,"Identité historique",
                    "Cette révision contient une ancienne identité. Utiliser les données de la personne enregistrée pour le nouveau calcul ?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                    return
                self.appliquer_identite(p)
        except (ErreurBase,ErreurCalcul) as exc:
            self.message("Calcul impossible",str(exc))
            return
        self.invalider()
        try:
            s = simuler(self.valeurs(), self.ref)
            self.afficher_fiche(s.fiche())
            self.simulation = s
            self.sauver_btn.setEnabled(True)
        except ErreurCalcul as exc:
            self.message("Calcul impossible", str(exc))
        except Exception:
            self.message("Calcul impossible", "Erreur interne. Aucune donnée n'a été journalisée.")

    def afficher_fiche(self, fiche):
        self.remplir(self.retenues, fiche["retenues"])
        self.remplir(self.carriere, fiche["lignes"])
        self.resume.setText(fiche["resume"])
        self.conditions.setHtml(conditions_html(fiche))
        self.pdf_btn.setEnabled(True)
        self.xlsx_btn.setEnabled(True)
        self.onglets.setCurrentIndex(1)

    def confirme_perte(self):
        if self.etat_initial is None or self.valeurs() == self.etat_initial:
            return True
        return QMessageBox.question(self, "Dossier non enregistré",
            "Abandonner les modifications non enregistrées ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes

    def nouveau_dossier(self):
        if self.confirme_perte():
            self.effacer()

    def closeEvent(self, event):
        if self.isVisible() and not self.confirme_perte():
            event.ignore()
        else:
            event.accept()

    def choisir_enregistrement(self):
        if self.revision_ouverte is None:
            return "nouvelle"
        box = QMessageBox(self)
        box.setWindowTitle("Enregistrer la carrière")
        box.setText(f"R{self.numero_revision()} ouverte. Choisissez le mode d’enregistrement.")
        box.setInformativeText("Écraser remplace définitivement le contenu de cette révision. Les autres révisions sont conservées.")
        nouvelle = box.addButton("Nouvelle révision", QMessageBox.ButtonRole.AcceptRole)
        remplacer = box.addButton("Écraser la révision", QMessageBox.ButtonRole.DestructiveRole)
        annuler = box.addButton(QMessageBox.StandardButton.Cancel)
        box.setDefaultButton(nouvelle)
        box.setEscapeButton(annuler)
        box.exec()
        return "nouvelle" if box.clickedButton() is nouvelle else "remplacer" if box.clickedButton() is remplacer else None

    def enregistrer(self):
        if self.simulation is None:
            return
        choix = self.choisir_enregistrement()
        if choix is None:
            return
        description = self.demander_description(choix)
        if description is None:
            return
        try:
            v = self.valeurs()
            identite_valide(v)
            s = self.simulation
            revision = self.base.enregistrer(v, s.fiche(), resultat_serialise(s.resultat),
                    s.exporter("pdf"), s.exporter("xlsx"),
                    dossier_ouvert=self.dossier_ouvert, parent_id=self.revision_ouverte,
                    remplacer_id=self.revision_ouverte if choix == "remplacer" else None,description=description)
            self.dossier_ouvert = v["matricule"]
            self.revision_ouverte = revision
            for cle in IDENTITE:
                self.champs[cle].setReadOnly(True)
            self.etat_initial = self.valeurs()
            self.sauver_btn.setEnabled(False)
            self.liste.actualiser()
            self.actualiser_revisions()
            self.statusBar().showMessage(f"R{self.numero_revision()} remplacée." if choix == "remplacer" else f"Carrière enregistrée — R{self.numero_revision()}.", 6000)
        except (ErreurBase, ErreurCalcul) as exc:
            self.message("Enregistrement impossible", str(exc))
        except Exception:
            self.message("Enregistrement impossible", "La base locale n’a pas pu être mise à jour.")

    def restaurer_entrees(self, v):
        self.effacer()
        self.statut.setCurrentIndex(self.statut.findData(v["statut"]))
        self.groupe.setCurrentIndex(self.groupe.findData(v["groupe"]))
        self.sous_groupe.setCurrentIndex(self.sous_groupe.findData(v["sous_groupe_id"]))
        self.duree.setCurrentIndex(self.duree.findText(v["duree_service"]))
        self.reduction.setValue(int(v["reduction"]))
        for k,w in self.champs.items():
            w.setText(afficher_iso(v[k]) if isinstance(w,ChampDate) else v[k])
        self.non_reussi.setChecked(v["examen_non_reussi"])
        for p in v["periodes"]:
            self.ajouter_periode()
            i = self.periodes.rowCount()-1
            self.periodes.setItem(i,0,QTableWidgetItem(p["employeur"]))
            for j,k in ((1,"debut"),(2,"fin")):
                self.periodes.cellWidget(i,j).setText(afficher_iso(p[k]))

    def ouvrir_dossier(self, matricule, revision, *, onglet=1, confirmer=True):
        if confirmer and not self.confirme_perte():
            return
        try:
            archive = self.base.ouvrir(matricule, revision)
            self.restaurer_entrees(archive["entrees"])
            self.dossier_ouvert = matricule
            self.revision_ouverte = revision
            for cle in IDENTITE:
                self.champs[cle].setReadOnly(True)
            self.archive = archive
            self.afficher_fiche(archive["fiche"])
            self.sauver_btn.setEnabled(False)
            self.etat_initial = self.valeurs()
            self.actualiser_revisions()
            self.onglets.setCurrentIndex(onglet)
            self.statusBar().showMessage(f"R{self.numero_revision()} chargée sans recalcul.")
        except Exception:
            self.message("Ouverture impossible", "La révision locale ne peut pas être ouverte.")

    def supprimer_revision(self, matricule, revision):
        numero = self.numero_revision(matricule,revision)
        texte = f"Supprimer définitivement R{numero} ? La personne et les autres révisions seront conservées."
        if self.dossier_ouvert == matricule and self.revision_ouverte == revision and self.valeurs() != self.etat_initial:
            texte += "\nLes modifications non enregistrées de la fiche ouverte seront également abandonnées."
        if QMessageBox.question(self, "Supprimer la révision", texte,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        try:
            self.base.supprimer_revision(matricule, revision)
            if self.dossier_ouvert == matricule and self.revision_ouverte == revision:
                onglet = self.onglets.currentIndex()
                restantes = self.base.revisions(matricule)
                if restantes:
                    self.ouvrir_dossier(matricule,restantes[0]["id"],onglet=onglet,confirmer=False)
                else:
                    self.ouvrir_personne_sans_carriere(matricule,confirmer=False)
            self.liste.actualiser()
            self.actualiser_revisions()
            self.statusBar().showMessage(f"R{numero} supprimée.", 6000)
        except ErreurBase as exc:
            self.message("Suppression impossible", str(exc))
        except Exception:
            self.message("Suppression impossible", "La base locale n’a pas pu être mise à jour.")

    def supprimer_dossier(self, matricule):
        if QMessageBox.question(self, "Supprimer le dossier",
                "Supprimer le dossier et toutes ses révisions ? Les fichiers exportés et sauvegardes ne sont pas supprimés.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        try:
            self.base.supprimer(matricule)
            if self.dossier_ouvert == matricule:
                self.effacer()
            self.liste.actualiser()
        except Exception:
            self.message("Suppression impossible", "La base locale n’a pas pu être mise à jour.")

    def exporter(self, format):
        if self.simulation is None and self.archive is None:
            return
        fichier_nom = self.archive["fiche"]["fichier"] if self.archive else termes(self.simulation.dossier.est_employe, self.simulation.dossier.sous_groupe_id)["fichier"]
        chemin, _ = QFileDialog.getSaveFileName(self, "Enregistrer la fiche", fichier_nom + "." + format,
                                                f"Document {format.upper()} (*.{format})")
        if not chemin:
            return
        if Path(chemin).suffix.lower() != "." + format:
            # Ne jamais ajouter une extension après la confirmation d'écrasement.
            self.message("Extension incorrecte", "Choisissez un fichier avec l'extension ." + format)
            return
        try:
            donnees = self.archive[format] if self.archive else self.simulation.exporter(format)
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
    chemin = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)) / "dossiers.sqlite3"
    try:
        base = BaseDossiers(chemin)
    except Exception:
        QMessageBox.critical(None, "Base locale", "Impossible d’ouvrir la base locale. Aucune réinitialisation automatique.")
        return 1
    try:
        fenetre = Fenetre(base)
        fenetre.show()
        return app.exec()
    finally:
        base.fermer()


if __name__ == "__main__":
    sys.exit(main())
