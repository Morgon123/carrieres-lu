"""Liste des dossiers et révisions locales. Aucun SQL dans les widgets."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit,
    QLabel, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QComboBox, QPushButton)


class ListeDossiers(QWidget):
    def __init__(self, base, ouvrir, supprimer, signaler, supprimer_revision):
        super().__init__()
        self.base, self.ouvrir, self.supprimer, self.signaler = base, ouvrir, supprimer, signaler
        self.supprimer_revision = supprimer_revision
        l = QVBoxLayout(self)
        f = QFormLayout()
        self.filtres = {}
        for cle, label in (("matricule","Matricule"),("nom","Nom"),("prenom","Prénom")):
            w = QLineEdit()
            w.setPlaceholderText("Recherche partielle")
            w.setMaxLength(100)
            f.addRow(label,w)
            self.filtres[cle] = w
            w.textChanged.connect(self.actualiser)
        l.addLayout(f)
        self.compteur = QLabel("")
        l.addWidget(self.compteur)
        self.table = QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(["Matricule","Nom","Prénom","Révisions"])
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2,QHeaderView.ResizeMode.Stretch)
        l.addWidget(self.table,1)
        row = QHBoxLayout()
        row.addWidget(QLabel("Révision :"))
        self.versions = QComboBox()
        row.addWidget(self.versions,1)
        self.btn_ouvrir = QPushButton("Ouvrir")
        self.btn_ouvrir.setObjectName("primaire")
        self.btn_supprimer = QPushButton("Supprimer le dossier")
        self.btn_supprimer_revision = QPushButton("Supprimer la révision")
        row.addWidget(self.btn_ouvrir)
        row.addWidget(self.btn_supprimer_revision)
        row.addWidget(self.btn_supprimer)
        l.addLayout(row)
        self.table.itemSelectionChanged.connect(self.selection)
        self.table.cellDoubleClicked.connect(lambda *_: self.ouvrir_selection())
        self.btn_ouvrir.clicked.connect(self.ouvrir_selection)
        self.btn_supprimer.clicked.connect(self.supprimer_selection)
        self.btn_supprimer_revision.clicked.connect(self.supprimer_revision_selection)
        self.actualiser()

    def matricule(self):
        items = self.table.selectedItems()
        if not items:
            return None
        return self.table.item(items[0].row(),0).text()

    def actualiser(self, *_):
        try:
            courant = self.matricule()
            lignes = self.base.chercher(**{k:w.text() for k,w in self.filtres.items()})
            self.table.blockSignals(True)
            try:
                self.table.setRowCount(min(500,len(lignes)))
                self.table.clearSelection()
                for i,r in enumerate(lignes[:500]):
                    for j,k in enumerate(("matricule","nom","prenom","nombre")):
                        self.table.setItem(i,j,QTableWidgetItem(str(r[k])))
                    if r["matricule"] == courant:
                        self.table.selectRow(i)
            finally:
                self.table.blockSignals(False)
            self.compteur.setText("Plus de 500 dossiers — affinez la recherche." if len(lignes)>500
                                  else f"{len(lignes)} dossier(s)")
            self.selection()
        except Exception:
            self.signaler("Base locale", "La recherche n'a pas pu être effectuée.")

    def selection(self):
        m = self.matricule()
        self.versions.clear()
        if m:
            try:
                for r in self.base.revisions(m):
                    self.versions.addItem(f"Révision {r['id']} — {r['cree_utc'][:19].replace('T',' ')} UTC",r["id"])
            except Exception:
                self.signaler("Base locale","Impossible de lire les révisions.")
        self.btn_ouvrir.setEnabled(self.versions.count()>0)
        self.btn_supprimer.setEnabled(bool(m))
        self.btn_supprimer_revision.setEnabled(self.versions.count()>1)

    def ouvrir_selection(self):
        m, revision = self.matricule(), self.versions.currentData()
        if m is not None and revision is not None:
            self.ouvrir(m, revision)

    def supprimer_selection(self):
        m = self.matricule()
        if m is not None:
            self.supprimer(m)

    def supprimer_revision_selection(self):
        m, revision = self.matricule(), self.versions.currentData()
        if m is not None and revision is not None and self.versions.count()>1:
            self.supprimer_revision(m, revision)
