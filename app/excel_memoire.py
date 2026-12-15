"""Écriture XLSX sans fichier temporaire de feuille.

openpyxl 3.1.5 écrit normalement chaque feuille dans un fichier temporaire,
même si Workbook.save reçoit un BytesIO. Cette adaptation utilise son
WorksheetWriter avec un flux mémoire. Les API internes utilisées doivent
être revérifiées à chaque mise à jour d'openpyxl.
"""
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from openpyxl.drawing.spreadsheet_drawing import SpreadsheetDrawing
from openpyxl.worksheet._writer import WorksheetWriter
from openpyxl.writer.excel import ExcelWriter


class ExcelWriterMemoire(ExcelWriter):
    def write_worksheet(self, ws):
        if self.workbook.write_only:
            raise ValueError("Le classeur doit être en mode normal.")
        ws._drawing = SpreadsheetDrawing()
        ws._drawing.charts = ws._charts
        ws._drawing.images = ws._images
        with BytesIO() as feuille:
            writer = WorksheetWriter(ws, out=feuille)
            try:
                writer.write()
                ws._rels = writer._rels
                self._archive.writestr(ws.path[1:], feuille.getvalue())
                self.manifest.append(ws)
            finally:
                writer.close()


def enregistrer_memoire(wb):
    with BytesIO() as stream:
        with ZipFile(stream, "w", ZIP_DEFLATED, allowZip64=True) as archive:
            ExcelWriterMemoire(wb, archive).write_data()
        return stream.getvalue()
