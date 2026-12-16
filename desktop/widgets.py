"""Saisie des dates civiles : affichage français, ISO strict pour le moteur."""
from datetime import date
import re
from PySide6.QtWidgets import QLineEdit


def afficher_iso(valeur):
    if not valeur:
        return ""
    d = date.fromisoformat(valeur)
    return f"{d.day:02d}-{d.month:02d}-{d.year:04d}"


def iso_saisie(texte):
    """Ne pas interpréter une date ISO saisie par erreur comme une date française."""
    texte = texte.strip()
    if not texte:
        return ""
    if not re.fullmatch(r"[0-9]{2}-[0-9]{2}-[0-9]{4}", texte):
        return "INVALIDE"
    j, m, a = map(int, texte.split("-"))
    try:
        return date(a, m, j).isoformat()
    except ValueError:
        return "INVALIDE"


class ChampDate(QLineEdit):
    def __init__(self):
        super().__init__()
        self.setPlaceholderText("JJ-MM-AAAA")
        self.setAccessibleDescription("Date au format JJ-MM-AAAA ; huit chiffres acceptés.")
        self.setMaxLength(32)
        self.textChanged.connect(self.normaliser)

    def normaliser(self, texte):
        # Une saisie ou un collage de huit chiffres reçoit les séparateurs.
        # Ne jamais corriger silencieusement le jour, le mois ou l'année.
        if re.fullmatch(r"[0-9]{8}", texte):
            self.setText(texte[:2] + "-" + texte[2:4] + "-" + texte[4:])

    def iso(self):
        return iso_saisie(self.text())

    def erreur(self, message):
        invalide = bool(message)
        if self.property("invalide") != invalide:
            self.setProperty("invalide", invalide)
            self.style().unpolish(self)
            self.style().polish(self)
            self.update()
        self.setToolTip(message or "Format : JJ-MM-AAAA")
        self.setAccessibleDescription(message or "Date au format JJ-MM-AAAA")


def style_application(app):
    """Palette et typographie alignées sur la feuille de style de l'édition web."""
    from PySide6.QtGui import QFont, QFontDatabase, QPalette, QColor
    import sys
    app.setStyle("Fusion")
    font = QFont("Segoe UI") if sys.platform == "win32" else QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
    font.setPixelSize(13)
    app.setFont(font)
    palette = QPalette()
    for role, couleur in (
        (QPalette.ColorRole.Window, "#f4f7f9"), (QPalette.ColorRole.WindowText, "#172b3b"),
        (QPalette.ColorRole.Base, "#ffffff"), (QPalette.ColorRole.AlternateBase, "#f8fafb"),
        (QPalette.ColorRole.Text, "#172b3b"), (QPalette.ColorRole.Button, "#ffffff"),
        (QPalette.ColorRole.ButtonText, "#205c76"), (QPalette.ColorRole.Highlight, "#205c76"),
        (QPalette.ColorRole.HighlightedText, "#ffffff"),
    ):
        palette.setColor(role, QColor(couleur))
    app.setPalette(palette)
    app.setStyleSheet("""
        QMainWindow, QScrollArea, QWidget#contenu { background: #f4f7f9; color: #172b3b; }
        QLabel#marque { background: #17384b; color: white; font-size: 20px;
            font-weight: 700; padding: 9px 14px; border-radius: 5px; }
        QLabel#apercu { background: #edf5f8; color: #164e66; border: 1px solid #d8e1e8;
            border-radius: 5px; padding: 6px; font-weight: 600; }
        QLabel#erreurs { color: #8b2525; background: #fdf0ee;
            border: 1px solid #e3b2ac; border-radius: 5px; padding: 8px; }
        QGroupBox { background: white; border: 1px solid #d8e1e8; border-radius: 9px;
            margin-top: 12px; padding: 10px 8px 7px; font-weight: 600; }
        QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 5px; color: #205c76; }
        QLineEdit, QComboBox, QSpinBox { background: white; border: 1px solid #aebfca;
            border-radius: 5px; padding: 3px 6px; min-height: 17px; color: #172b3b; }
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border: 1px solid #277f9c; }
        QLineEdit[invalide="true"] { border: 1px solid #a52c2c; background: #fdf0ee; }
        QLineEdit:disabled, QComboBox:disabled { background: #edf1f3; color: #526474; }
        QPushButton { background: white; color: #205c76; border: 1px solid #aebfca;
            border-radius: 5px; padding: 6px 12px; font-weight: 600; }
        QPushButton:hover { background: #e6eff4; }
        QPushButton#primaire { background: #205c76; color: white; border-color: #205c76; }
        QPushButton#primaire:hover { background: #17475b; }
        QPushButton:disabled, QPushButton#primaire:disabled { background: #edf1f3; color: #75828c; border-color: #d8e1e8; }
        QTabWidget::pane { border: 1px solid #d8e1e8; background: #f4f7f9; }
        QTabBar::tab { background: #e6eff4; color: #526474; padding: 7px 11px; border: 1px solid #d8e1e8; }
        QTabBar::tab:selected { background: white; color: #205c76; font-weight: 600; }
        QTableWidget { background: white; alternate-background-color: #f8fafb;
            gridline-color: #d8e1e8; border: 1px solid #d8e1e8; font-size: 11px; }
        QTableWidget#resultatsTable { font-size: 13px; }
        QTableWidget#resultatsTable::item { font-size: 13px; }
        QHeaderView::section { font-size: 11px; background: #e6eff4; color: #172b3b; padding: 6px 8px;
            border: 0; border-bottom: 1px solid #d8e1e8; font-weight: 600; }
        QTableWidget::item { padding: 5px; }
        QLineEdit#datePeriode { min-height: 25px; padding: 2px 6px; margin: 1px 3px; border-radius: 4px; }
        QLineEdit#datePeriode:focus { border: 1px solid #277f9c; }
        QLineEdit#datePeriode[invalide="true"] { border: 1px solid #a52c2c; background: #fdf0ee; }
        QLabel#identiteActive { font-weight: 600; color: #205c76; padding: 4px; }
        QMenuBar { background: white; color: #172b3b; }
        QMenuBar::item { padding: 5px 9px; }
        QMenuBar::item:selected, QMenu::item:selected { background: #e6eff4; color: #172b3b; }
        QMenu::item { padding: 6px 18px; }
        QTextBrowser { background: white; color: #172b3b; border: 1px solid #d8e1e8; }
        QPlainTextEdit { background: white; color: #172b3b; border: 1px solid #d8e1e8; padding: 10px; }
    """)
