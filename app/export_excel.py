"""Export d'une fiche de traitement, inspirée de la maquette Excel fournie.
Les résultats sont ceux du moteur; aucune formule Excel de carrière indépendante.
"""
from app.excel_memoire import enregistrer_memoire

from openpyxl import Workbook
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.page import PageMargins
from openpyxl.utils import get_column_letter

from app.engine.calcul import ajouter_mois, reporter
from app.engine.accessoires import supplement_55
from app.terminologie import termes, libelles_evenements, AVERTISSEMENT, cycle_management_public
from app.bases_legales import bases_legales, NOTE_BASES

DATE_FMT = "dd/mm/yyyy"
BLEU = "DCE6F1"
ROUGE = "FF8B2525"
FOND_AVERTISSEMENT = "FFFDF0EE"
TRAIT = Side(style="thin", color="818181")
CADRE = Border(left=TRAIT, right=TRAIT, top=TRAIT, bottom=TRAIT)
ECHELONS = {"ECHELON_FICTIF", "AVANCEMENT_ECHELON"}


def remarques(e, r, ref, natures):
    natures = libelles_evenements(natures, r.carriere_id.startswith("E_"))
    notes = []
    if e.nature not in ECHELONS and natures[e.nature]:
        notes.append(natures[e.nature])
    if e.detail:
        notes.append(e.detail)
    if ref.terminal(r.carriere_id, e.situation):
        notes.append("Max.")
    return " — ".join(notes)


def ecrire(ws, row, start, end, value=None, *, bold=False, fill=None, border=False,
           align="center", date=False, size=11, color="000000"):
    for col in range(start, end + 1):
        cell = ws.cell(row, col)
        if border:
            cell.border = CADRE
        if fill:
            cell.fill = PatternFill("solid", fgColor=fill)
    if start != end:
        ws.merge_cells(start_row=row, start_column=start, end_row=row, end_column=end)
    c = ws.cell(row, start)
    c.value = value
    # Les noms et les employeurs sont du texte, même s'ils commencent par "=".
    if isinstance(value, str):
        c.data_type = "s"
    c.font = Font(name="Calibri", size=size, bold=bold, color=color)
    c.alignment = Alignment(horizontal=align, vertical="center", wrap_text=True)
    if date:
        c.number_format = DATE_FMT
    return c


def ecrire_avertissement(ws, row, end):
    c = ecrire(ws,row,2,end,align="left",size=10,fill=FOND_AVERTISSEMENT,color=ROUGE)
    c.value = CellRichText(
        TextBlock(InlineFont(rFont="Calibri",sz=10,b=True,color=ROUGE),"Avertissement :"),
        TextBlock(InlineFont(rFont="Calibri",sz=10,b=False,color=ROUGE)," "+AVERTISSEMENT),
    )


def mise_en_page(ws, last_col, last_row):
    ws.sheet_view.showGridLines = False
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = ws.ORIENTATION_PORTRAIT
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_margins = PageMargins(left=.35, right=.35, top=.45, bottom=.45,
                                 header=.15, footer=.2)
    ws.print_options.horizontalCentered = True
    ws.oddFooter.center.text = "Carrières LU — Simulation non officielle — Règles au 01/08/2026"
    ws.oddFooter.center.size = 9
    ws.oddFooter.center.font = "Calibri,Regular"
    ws.oddFooter.right.text = "Page &P / &N"
    ws.oddFooter.right.size = 9
    ws.print_area = f"B1:{get_column_letter(last_col)}{last_row}"


def exporter_fiche(d, r, ref, natures, fins):
    t = termes(d.est_employe, d.sous_groupe_id)
    wb = Workbook()
    ws = wb.active
    ws.title = t["fiche"]
    wb.properties.creator = "Carrières LU"
    wb.properties.title = t["fiche"]
    # Même découpage B:W que la fiche de référence, avec les dates et
    # les remarques légèrement élargies pour les longues simulations.
    widths = {1:2, 5:8.5, 6:2, 8:2, 18:2, 20:6.5, 21:2, 22:5.7, 23:5.7}
    for col in range(1,24):
        ws.column_dimensions[get_column_letter(col)].width = widths.get(col,5.7 if col <= 7 else 5.2)
    ws.sheet_format.defaultRowHeight = 16
    ecrire(ws, 1, 2, 23, t["fiche"].upper(), bold=True, border=True, size=13)
    ws.row_dimensions[1].height = 23
    ecrire(ws,2,2,23,"SIMULATION NON OFFICIELLE — Résultats indicatifs",bold=True,align="left",size=10,fill=FOND_AVERTISSEMENT,color=ROUGE)
    ws.row_dimensions[2].height = 20
    sous = ref.sous_groupes[r.sous_groupe_id]
    groupe = f'{sous["groupe"]} - {sous["libelle"]}'
    age = ajouter_mois(d.naissance.replace(day=1), 55*12+1)
    for row, label, value, is_date in [
        (3,"Nom et Prénom",d.nom,False),
        (7,t["entree"],d.nomination_provisoire,True),
        (9,t["debut"],r.nomination_definitive,True),
        (11,t["groupe"],groupe,False),
    ]:
        ecrire(ws,row,2,7,label,fill=BLEU,align="left")
        ecrire(ws,row,9,23,value,fill=BLEU,date=is_date)
    ecrire(ws,5,2,6,"Date de naissance",fill=BLEU,align="left")
    ecrire(ws,5,7,12,d.naissance,fill=BLEU,date=True)
    ecrire(ws,5,14,17,"55 ans",fill=BLEU,align="left")
    ecrire(ws,5,19,23,age,fill=BLEU,date=True)
    ws.row_dimensions[11].height = 26
    ecrire(ws,13,2,23,"Périodes computables",bold=True,border=True)
    for a,b,v in [(2,7,"Employeur"),(9,14,"Du"),(15,20,"Au"),(22,22,"A"),(23,23,"M")]:
        ecrire(ws,14,a,b,v,bold=True,border=True)
    row = 15
    for p in sorted(r.periodes, key=lambda p: (p.periode.debut, p.periode.fin)):
        for a,b,v,is_date in [
            (2,7,p.periode.employeur,False),(9,11,p.periode.debut,True),
            (12,14,p.debut_retenu,True),(15,17,p.periode.fin,True),
            (18,20,p.fin_retenue,True),(22,22,p.mois//12,False),(23,23,p.mois%12,False),
        ]:
            ecrire(ws,row,a,b,v,date=is_date,border=True,bold=(a in (12,18,22,23)))
        ws.row_dimensions[row].height = max(17, 15 * ((len(p.periode.employeur)+28)//29))
        row += 1
    ecrire(ws,row,15,20,"Total",bold=True,border=True,fill=BLEU)
    ecrire(ws,row,22,22,r.bonification_mois//12,bold=True,border=True,fill=BLEU)
    ecrire(ws,row,23,23,r.bonification_mois%12,bold=True,border=True,fill=BLEU)
    row += 2
    ecrire(ws,row,2,7,"Grade de computation",fill=BLEU,align="left")
    ecrire(ws,row,9,10,ref.carrieres[r.carriere_id]["grade_computation"],fill=BLEU)
    ecrire(ws,row,12,17,"Départ fictif",fill=BLEU,align="left")
    ecrire(ws,row,19,23,r.debut_fictif,fill=BLEU,date=True)
    row += 2
    for a,b,v in [(2,4,"Date"),(5,5,"Gr./Éch."),(6,9,"Échéance"),
                  (10,12,"Points"),(13,14,"Primes"),(15,23,"Remarques")]:
        ecrire(ws,row,a,b,v,bold=True,border=True)
    ws.row_dimensions[row].height = 21
    header = row
    lignes, hypotheses = supplement_55(d,r,ref)
    for ligne in lignes:
        row += 1
        e = ligne.evenement
        echelon = e.nature in ECHELONS
        note = remarques(e,r,ref,natures)
        for a,b,v,is_date in [
            (2,4,None if echelon else e.date,True),
            (5,5,f"{e.situation.grade}/{e.situation.echelon}",False),
            (6,9,e.date if echelon else None,True),
            (10,12,e.situation.points,False),(13,14,ligne.prime or None,False),
            (15,23,note,False),
        ]:
            ecrire(ws,row,a,b,v,date=is_date,border=True,align="left" if a==15 else "center",
                   bold=not echelon,
                   fill=BLEU if e.nature=="NOMINATION_DEFINITIVE" else None)
        ws.row_dimensions[row].height = max(17, 15*((len(note)+46)//47))
    row += 2
    ecrire(ws,row,2,23,fins[r.motif_fin],align="left",bold=True)
    ws.row_dimensions[row].height = 28
    row += 1
    ecrire(ws,row,2,23,"Projection V1 — seuls les points du supplément à 55 ans figurent dans Primes. Voir Conditions.",align="left",size=10)
    ws.row_dimensions[row].height = 28
    row += 1
    ecrire_avertissement(ws,row,23)
    ws.row_dimensions[row].height = 48
    mise_en_page(ws,23,row)
    ws.print_title_rows = f"{header}:{header}"

    detail = wb.create_sheet("Conditions")
    for col,w in {"A":2,"B":45,"C":19,"D":19,"E":18}.items():
        detail.column_dimensions[col].width = w
    ecrire(detail,1,2,5,"CONDITIONS ET HYPOTHÈSES",bold=True,border=True,size=13)
    ecrire(detail,2,2,5,"SIMULATION NON OFFICIELLE — Résultats indicatifs",bold=True,align="left",size=10,fill=FOND_AVERTISSEMENT,color=ROUGE)
    detail.row_dimensions[2].height = 24
    ecrire(detail,3,2,5,f"{t['periode']} : {d.duree_service} mois — réduction : {d.reduction} mois.",align="left")
    for col,val in [(2,"Condition"),(3,"Date saisie"),(4,"Date d'effet")]:
        ecrire(detail,5,col,col,val,bold=True,fill=BLEU,border=True)
    row = 6
    for label,jour in [
        (t["examen"],d.examen),
        ("Cycle de management public" if cycle_management_public(d.sous_groupe_id) else "Formation 12 jours",d.formation_12),
        ("Formation 30 jours",d.formation_30),
        ("Deuxième examen",d.examen_2),
    ]:
        ecrire(detail,row,2,2,label,border=True,align="left")
        ecrire(detail,row,3,3,jour,border=True,date=True)
        ecrire(detail,row,4,4,reporter(jour) if jour else None,border=True,date=True)
        row += 1
    if d.examen_non_reussi:
        ecrire(detail,row,2,5,"Examen déclaré non réussi / non présenté.",align="left")
        row += 1
    for note in tuple(dict.fromkeys(r.hypotheses + hypotheses)) + (
        "Les dates présumées et avancements projetés ne constituent pas des décisions administratives.",
        t["reference_55"],
        f"Périmètre V1 : {t['statut'].lower()}, régime actuel, sans interruption; autres accessoires exclus.",
        "Validation juridique indépendante et validation métier complète encore à établir.",
        "Ce fichier contient un résultat calculé, non un moteur de simulation Excel.",
    ):
        row += 1
        ecrire(detail,row,2,5,note,align="left")
        detail.row_dimensions[row].height = 32
    row += 2
    ecrire(detail,row,2,5,"BASES LÉGALES",bold=True,border=True,size=13)
    row += 1
    ecrire(detail,row,2,5,NOTE_BASES,align="left",size=10)
    detail.row_dimensions[row].height = 42
    for rubrique in bases_legales(d,r,ref):
        row += 1
        ecrire(detail,row,2,5,rubrique.titre,align="left",bold=True,fill=BLEU)
        for reference in rubrique.references:
            row += 1
            cell = ecrire(detail,row,2,5,reference.libelle,align="left",size=10,color="FF205C76")
            cell.hyperlink = reference.url
            cell.font = Font(name="Calibri",size=10,color="FF205C76",underline="single")
            detail.row_dimensions[row].height = max(20,14*((len(reference.libelle)+79)//80))
        if rubrique.note:
            row += 1
            ecrire(detail,row,2,5,rubrique.note,align="left",size=10)
            detail.row_dimensions[row].height = max(22,14*((len(rubrique.note)+79)//80))
    row += 1
    ecrire_avertissement(detail,row,5)
    detail.row_dimensions[row].height = 68
    mise_en_page(detail,5,row)
    return enregistrer_memoire(wb)
