"""Fiche PDF A4 : couleurs du site, pagination automatique et conditions séparées."""
from io import BytesIO
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, PageBreak, Flowable,
)
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
from reportlab.pdfbase.pdfmetrics import stringWidth

from app.engine.calcul import reporter, ErreurCalcul
from app.engine.accessoires import supplement_55
from app.export_excel import ECHELONS, remarques
from app.terminologie import termes, AVERTISSEMENT, cycle_management_public
from app.bases_legales import bases_legales, NOTE_BASES

# Palette identique à app/static/style.css.
INK = colors.HexColor("#172b3b")
MUTED = colors.HexColor("#526474")
LINE = colors.HexColor("#d8e1e8")
ACCENT = colors.HexColor("#205c76")
HEADER = colors.HexColor("#e6eff4")
STRIPE = colors.HexColor("#f8fafb")
MILESTONE = colors.HexColor("#eaf2f7")
AUTO = colors.HexColor("#f0f5f8")
CALLOUT = colors.HexColor("#edf5f8")
NAVY = colors.HexColor("#17384b")
BLUE = colors.HexColor("#164e66")
WARNING = colors.HexColor("#8b2525")
WARNING_BG = colors.HexColor("#fdf0ee")

MARGIN = 28
WIDTH = A4[0] - 2 * MARGIN - 12  # marges internes de la Frame ReportLab
MARGE_BASSE = 62
HEIGHT = A4[1] - MARGIN - MARGE_BASSE - 12


def date_fr(d):
    return d.strftime("%d/%m/%Y") if d else "—"


def para(value, size=9, bold=False, color=INK, align=TA_LEFT):
    # ReportLab Paragraph accepte du balisage : échapper toutes les données.
    return Paragraph(escape(str(value)), ParagraphStyle(
        "fiche", fontName="Helvetica-Bold" if bold else "Helvetica",
        fontSize=size, leading=size * 1.18, textColor=color, alignment=align,
        splitLongWords=True, spaceBefore=0, spaceAfter=0,
    ))


def tableau(rows, widths, size, pad, *, special=None, numeric=(), center=(), champs_employeur=False):
    data = []
    special = special or {}
    for i, row in enumerate(rows):
        data.append([
            ChampEmployeur(v, size) if champs_employeur and i > 0 and j == 0
            and re.fullmatch(r"Période [1-9][0-9]*", str(v)) else
            para(v, size, bold=(i == 0 or special.get(i) in ("milestone", "total")
                               and not (special.get(i) == "milestone" and j == len(row)-1)),
                 align=TA_RIGHT if j in numeric else TA_CENTER if j in center else TA_LEFT)
            for j, v in enumerate(row)
        ])
    t = Table(data, colWidths=[WIDTH * x for x in widths], repeatRows=1,
              hAlign="LEFT", splitByRow=True, splitInRow=True)
    commands = [
        ("BACKGROUND", (0,0), (-1,0), HEADER),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, STRIPE]),
        ("LINEBELOW", (0,0), (-1,-1), .35, LINE),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("LEFTPADDING", (0,0), (-1,-1), 5),
        ("RIGHTPADDING", (0,0), (-1,-1), 5),
        ("TOPPADDING", (0,0), (-1,-1), pad),
        ("BOTTOMPADDING", (0,0), (-1,-1), pad),
    ]
    for i, nature in special.items():
        commands.append(("BACKGROUND", (0,i), (-1,i),
                         {"milestone": MILESTONE, "automatic": AUTO, "total": HEADER}[nature]))
    t.setStyle(TableStyle(commands))
    return t


def bandeau(text, size=10, background=CALLOUT):
    t = Table([[para(text, size, bold=True)]], colWidths=[WIDTH], hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),background),
                           ("TOPPADDING",(0,0),(-1,-1),5),
                           ("BOTTOMPADDING",(0,0),(-1,-1),5)]))
    return t


class ChampNom(Flowable):
    """Champ AcroForm imprimable, modifiable localement après téléchargement."""
    def __init__(self, nom):
        super().__init__()
        self.nom = " ".join(nom.split())
        self.height = 27

    def wrap(self, availWidth, availHeight):
        self.width = availWidth
        return self.width, self.height

    def draw(self):
        canvas = self.canv
        canvas.saveState()
        try:
            canvas.setFont("Helvetica", 7.5)
            canvas.setFillColor(MUTED)
            canvas.drawString(0, 20, "Nom et prénom")
            largeur = stringWidth(self.nom, "Helvetica-Bold", 11)
            taille = max(6, min(11, int(11 * (self.width - 6) / max(largeur, 1))))
            try:
                canvas.acroForm.textfieldRelative(
                    name="nom", tooltip="Nom et prénom", value=self.nom,
                    x=0, y=0, width=self.width, height=18,
                    fontName="Helvetica-Bold", fontSize=taille,
                    fillColor=colors.white, borderColor=LINE, textColor=INK,
                    borderWidth=.6, maxlen=200, annotationFlags="print",
                )
            except (KeyError, UnicodeError):
                raise ErreurCalcul(
                    "Certains caractères du nom ne sont pas pris en charge par le champ PDF. "
                    "Laissez le nom vide et complétez-le après téléchargement dans un lecteur PDF compatible."
                ) from None
        finally:
            canvas.restoreState()


class ChampEmployeur(Flowable):
    """Libellé générique éditable ; la personnalisation se fait sur l'appareil."""
    def __init__(self, valeur, taille):
        super().__init__()
        self.valeur = valeur
        self.taille = taille
        self.height = 36

    def wrap(self, availWidth, availHeight):
        self.width = availWidth
        return self.width, self.height

    def draw(self):
        self.canv.acroForm.textfieldRelative(
            name="employeur_" + self.valeur.split()[-1], tooltip=self.valeur,
            value=self.valeur, x=0, y=0, width=self.width, height=self.height,
            fontName="Helvetica-Bold", fontSize=self.taille, fillColor=colors.white,
            textColor=INK, borderColor=LINE, borderWidth=0,
            fieldFlags="multiline", maxlen=200, annotationFlags="print",
        )


def entete(d, r, ref, size, *, champs_editables=True):
    sous = ref.sous_groupes[r.sous_groupe_id]
    nom = ChampNom(d.nom) if champs_editables else [para("Nom et prénom", 7.5, color=MUTED), Spacer(1,2), para(d.nom, size+2, True)]
    identite = Table([[nom,
                       para(f'{sous["groupe"]} — {sous["libelle"]}', size+1, True, BLUE, TA_RIGHT)]],
                    colWidths=[WIDTH*.54, WIDTH*.46], hAlign="LEFT", splitByRow=True, splitInRow=True)
    identite.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,-1),HEADER),
        ("BOX",(0,0),(-1,-1),.6,LINE),
        ("LINEBEFORE",(0,0),(0,0),3,ACCENT),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("TOPPADDING",(0,0),(-1,-1),5),
        ("BOTTOMPADDING",(0,0),(-1,-1),5),
        ("LEFTPADDING",(0,0),(-1,-1),9),
        ("RIGHTPADDING",(0,0),(-1,-1),9),
    ]))
    return [
        para(termes(d.est_employe, d.sous_groupe_id)["fiche"], 19, True),
        Spacer(1,3),
        identite,
        Spacer(1,7),
    ]


def synthese(d, r, size):
    t = termes(d.est_employe, d.sous_groupe_id)
    labels = [t["entree"], t["debut"],
              "Bonification d’ancienneté", "Début fictif de la carrière"]
    values = [date_fr(d.nomination_provisoire), date_fr(r.nomination_definitive),
              f"{r.bonification_mois // 12} a. {r.bonification_mois % 12} m.",
              date_fr(r.debut_fictif)]
    cells = []
    for label, value in zip(labels, values):
        cells.append([para(label, max(7.5,size-1), color=MUTED),
                      Spacer(1,3), para(value, size+3, True, BLUE)])
    t = Table([cells], colWidths=[WIDTH/4]*4)
    t.setStyle(TableStyle([("BOX",(0,0),(-1,-1),.6,LINE),
                           ("INNERGRID",(0,0),(-1,-1),.6,LINE),
                           ("VALIGN",(0,0),(-1,-1),"TOP"),
                           ("TOPPADDING",(0,0),(-1,-1),6),
                           ("BOTTOMPADDING",(0,0),(-1,-1),6)]))
    return t


def fiche(d, r, ref, natures, fins, lignes, size, pad, *, champs_editables=True):
    t = termes(d.est_employe, d.sous_groupe_id)
    story = entete(d,r,ref,size,champs_editables=champs_editables) + [synthese(d,r,size), Spacer(1,8),
        para("Périodes computables", 12, True), Spacer(1,4)]
    periods = [["Employeur","Début","Début retenu","Fin","Fin retenue","Années","Mois"]]
    highlights = {}
    for p in sorted(r.periodes, key=lambda p: (p.periode.debut, p.periode.fin)):
        periods.append([p.periode.employeur, date_fr(p.periode.debut), date_fr(p.debut_retenu),
                        date_fr(p.periode.fin), date_fr(p.fin_retenue),
                        p.mois//12, p.mois%12])
        if p.automatique:
            highlights[len(periods)-1] = "automatic"
    periods.append(["Total","","","","",r.bonification_mois//12,r.bonification_mois%12])
    highlights[len(periods)-1] = "total"
    story += [tableau(periods, [.25,.145,.145,.145,.145,.09,.08],size,pad,
                      special=highlights, numeric=(5,6), champs_employeur=champs_editables),
              Spacer(1,8), para("Développement de la carrière",12,True), Spacer(1,3),
              para(f"Les lignes précédant {t['avant_debut']} correspondent à la computation fictive {t['initial']}.",
                   size-.3,color=MUTED), Spacer(1,3)]
    rows = [["Date","Gr./Éch.","Échéance","Points","Primes","Remarques"]]
    highlights = {}
    for ligne in lignes:
        e = ligne.evenement
        echelon = e.nature in ECHELONS
        rows.append(["" if echelon else date_fr(e.date),
                     f"{e.situation.grade}/{e.situation.echelon}",
                     date_fr(e.date) if echelon else "", e.situation.points,
                     ligne.prime or "", remarques(e,r,ref,natures)])
        if not echelon:
            highlights[len(rows)-1] = "milestone"
    story += [tableau(rows,[.15,.115,.15,.09,.09,.405],size,pad,
                      special=highlights,numeric=(3,4),center=(1,)),
              Spacer(1,5), bandeau(fins[r.motif_fin],size)]
    return story


def conditions(d,r,hypotheses,ref):
    t = termes(d.est_employe, d.sous_groupe_id)
    sous = ref.sous_groupes[r.sous_groupe_id]
    story = [para("Conditions et hypothèses",19,True),Spacer(1,5),
             para(f'{sous["groupe"]} — {sous["libelle"]}',10,color=MUTED),Spacer(1,12),
             para(f"Date de naissance : {date_fr(d.naissance)} · {t['periode']} : "
                  f"{d.duree_service} mois, réduction : {d.reduction} mois.",10),
             Spacer(1,10)]
    rows = [["Condition","Date saisie","Date d’effet"]]
    for label, jour in [
        (t["examen"],d.examen),
        ("Cycle de management public" if cycle_management_public(d.sous_groupe_id) else "Formation 12 jours",d.formation_12),
        ("Formation 30 jours",d.formation_30),("Deuxième examen",d.examen_2),
    ]:
        if jour:
            rows.append([label,date_fr(jour),date_fr(reporter(jour))])
    if len(rows)>1:
        story += [tableau(rows,[.56,.22,.22],10,5),Spacer(1,10)]
    if d.examen_non_reussi:
        story += [para(f"{t['examen']} déclaré non réussi / non présenté.",10),Spacer(1,8)]
    for h in dict.fromkeys(r.hypotheses+hypotheses):
        story += [para("• "+h,10),Spacer(1,5)]
    story += [Spacer(1,10), para(
        "Projection selon les règles de la V1, sans limite d'âge, sans interruption. "
        "Seul le supplément personnel à 55 ans est inclus dans la colonne Primes (en points indiciaires). " +
        t["reference_55"] + " "
        "Les autres accessoires sont exclus. Les conditions présumées et les avancements simulés ne sont pas "
        "des décisions administratives. Validation métier complète encore à établir.",
        10,color=MUTED)]
    story += [Spacer(1,12),para("Bases légales",13,True),
              Spacer(1,3),para(NOTE_BASES,8.5,color=MUTED),Spacer(1,5)]
    # Une ligne par rubrique, avec références cliquables et notes distinctes.
    rows = []
    for rubrique in bases_legales(d,r,ref):
        textes = [
            Paragraph('<link href="' + escape(reference.url, {'"': '&quot;'}) +
                      '" color="#205c76">' + escape(reference.libelle) + '</link>',
                      para("",8.5).style)
            for reference in rubrique.references
        ]
        if rubrique.note:
            textes.append(para(rubrique.note,8,color=MUTED))
        rows.append([para(rubrique.titre,8.5,True),textes])
    if rows:
        t_bases = Table(rows,colWidths=[WIDTH*.29,WIDTH*.71],hAlign="LEFT",splitByRow=True)
        t_bases.setStyle(TableStyle([
            ("VALIGN",(0,0),(-1,-1),"TOP"),
            ("LINEBELOW",(0,0),(-1,-1),.35,LINE),
            ("TOPPADDING",(0,0),(-1,-1),3),
            ("BOTTOMPADDING",(0,0),(-1,-1),3),
            ("LEFTPADDING",(0,0),(-1,-1),4),
            ("RIGHTPADDING",(0,0),(-1,-1),4),
        ]))
        story.append(t_bases)
    return story


def mesurer(story):
    return sum(f.wrap(WIDTH,HEIGHT)[1]+f.getSpaceBefore()+f.getSpaceAfter() for f in story)


def pied(canvas, doc):
    canvas.saveState()
    avertissement = Paragraph("<b>Avertissement :</b> " + escape(AVERTISSEMENT),
                              para("",8,color=WARNING).style)
    largeur = A4[0]-2*MARGIN
    marge = 5
    _, hauteur = avertissement.wrap(largeur-2*marge,MARGE_BASSE)
    canvas.setFillColor(WARNING_BG)
    canvas.roundRect(MARGIN,23,largeur,hauteur+2*marge,3,stroke=0,fill=1)
    avertissement.drawOn(canvas,MARGIN+marge,23+marge)
    canvas.setStrokeColor(LINE)
    canvas.line(MARGIN,22,A4[0]-MARGIN,22)
    canvas.setFont("Helvetica",8)
    canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN,11,"Carrières LU · "+doc.title)
    canvas.drawRightString(A4[0]-MARGIN,11,str(doc.page))
    canvas.restoreState()


def exporter_pdf(d,r,ref,natures,fins, *, champs_editables=True):
    lignes,hypotheses = supplement_55(d,r,ref)
    # Ajuster d'abord la densité; ne jamais tronquer ni réduire sous 8 points.
    for size,pad in [(10,3),(9.5,2.4),(9,2),(8.5,1.5),(8,1)]:
        story = fiche(d,r,ref,natures,fins,lignes,size,pad,champs_editables=champs_editables)
        if mesurer(story) <= HEIGHT-3:
            break
    # Si la fiche reste trop longue, les tableaux se poursuivent naturellement.
    # Les conditions commencent toujours sur une page distincte.
    story += [PageBreak()] + conditions(d,r,hypotheses,ref)
    stream = BytesIO()
    doc = SimpleDocTemplate(stream,pagesize=A4,leftMargin=MARGIN,rightMargin=MARGIN,
                            topMargin=MARGIN,bottomMargin=MARGE_BASSE,
                            title=termes(d.est_employe, d.sous_groupe_id)["fiche"],author="Carrières LU")
    doc.build(story,onFirstPage=pied,onLaterPages=pied)
    return stream.getvalue()
