"""Rendu local des conditions archivées, avec liens explicites et texte échappé."""
from html import escape
from urllib.parse import urlsplit
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QTextBrowser

HOTES = {"data.legilux.public.lu", "legilux.public.lu", "maint.gouvernement.lu"}


def lien_autorise(url):
    try:
        p = urlsplit(url)
        return (p.scheme == "https" and p.hostname in HOTES
                and p.username is None and p.password is None and p.port in (None,443)
                and not any(ord(c)<32 or c.isspace() for c in url))
    except (ValueError,TypeError):
        return False


def lien_html(libelle,url):
    if lien_autorise(url):
        return f'<p style="margin:3px 0;"><a style="color:#205c76;text-decoration:underline;" href="{escape(url,quote=True)}">{escape(libelle)}</a></p>'
    return "<p>"+escape(libelle+" — "+url)+"</p>"


def titre(texte,niveau=3):
    return f'<h{niveau} style="color:#172b3b;font-size:{19 if niveau==2 else 15}px;font-weight:700;margin:14px 0 6px;">{escape(texte)}</h{niveau}>'


def paragraphe(texte, note=False):
    return '<p style="margin:4px 0;color:'+("#526474" if note else "#172b3b")+';">'+escape(texte).replace("\n","<br>")+"</p>"


def conditions_html(fiche):
    """Les anciennes révisions restent lisibles, sans recalcul ni accès réseau."""
    parties = [titre("Conditions et hypothèses",2)]
    structure = fiche.get("conditions_structure")
    if structure:
        for h in structure["hypotheses"]:
            parties.append(paragraphe("• "+h))
        parties += [paragraphe(t,True) for t in structure["notes"]]
        parties += [titre("Bases légales",2),paragraphe(structure["introduction"],True)]
        for r in structure["rubriques"]:
            parties.append(titre(r["titre"]))
            for ref in r["references"]:
                parties.append(lien_html(ref["libelle"],ref["url"]))
            if r["note"]:
                parties.append(paragraphe(r["note"],True))
    else:
        lignes = fiche["conditions"].splitlines()
        for i,ligne in enumerate(lignes):
            if not ligne or ligne=="Conditions et hypothèses":
                continue
            if ligne=="Bases légales":
                parties.append(titre(ligne,2))
                continue
            libelle,sep,url = ligne.rpartition(" — ")
            if sep and lien_autorise(url):
                parties.append(lien_html(libelle,url))
            elif i+1<len(lignes) and lien_autorise(lignes[i+1].rpartition(" — ")[2]):
                parties.append(titre(ligne))
            else:
                parties.append(paragraphe(ligne))
    return '<html><body style="font-size:14px;color:#172b3b;">'+"".join(parties)+"</body></html>"


class ConditionsBrowser(QTextBrowser):
    def __init__(self):
        super().__init__()
        self.setOpenLinks(False)
        self.setOpenExternalLinks(False)
        self.anchorClicked.connect(self.ouvrir_lien)
        self.document().setDocumentMargin(14)

    def ouvrir_lien(self,url):
        if lien_autorise(url.toString()):
            QDesktopServices.openUrl(QUrl(url))

    def loadResource(self, type, name):
        # Aucune ressource externe, locale ou distante, chargée par le document.
        return None
