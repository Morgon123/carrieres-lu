"""Persistance locale explicite : dossiers uniques et révisions enregistrées explicitement.

Aucun accès réseau. Une révision conserve ses entrées, sa présentation, le
résultat structuré et les deux documents effectivement produits. Le catalogue
historique éditable et le rendu de fiches modifiées seront ajoutés séparément.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import sqlite3
import unicodedata

from desktop.service import identite_valide

SCHEMA = 1
MAX_JSON = 4 * 1024 * 1024
MAX_EXPORT = 16 * 1024 * 1024

DDL = """
CREATE TABLE dossiers (
    matricule TEXT PRIMARY KEY NOT NULL CHECK(typeof(matricule)='text' AND
        length(matricule)=13 AND matricule NOT GLOB '*[^0-9]*'),
    nom TEXT NOT NULL CHECK(length(trim(nom)) BETWEEN 1 AND 100),
    prenom TEXT NOT NULL CHECK(length(trim(prenom)) BETWEEN 1 AND 100),
    nom_recherche TEXT NOT NULL,
    prenom_recherche TEXT NOT NULL
);
CREATE TABLE revisions (
    id INTEGER PRIMARY KEY,
    matricule TEXT NOT NULL REFERENCES dossiers(matricule) ON DELETE CASCADE,
    parent_id INTEGER,
    cree_utc TEXT NOT NULL,
    moteur TEXT NOT NULL,
    reference_statutaire TEXT NOT NULL,
    hash_catalogue TEXT NOT NULL,
    entrees TEXT NOT NULL,
    fiche TEXT NOT NULL,
    resultat TEXT NOT NULL,
    pdf BLOB NOT NULL,
    xlsx BLOB NOT NULL,
    UNIQUE(matricule,id),
    FOREIGN KEY(matricule,parent_id) REFERENCES revisions(matricule,id)
        DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX revisions_dossier ON revisions(matricule,id DESC);
PRAGMA user_version=1;
"""


class ErreurBase(ValueError):
    pass


def normaliser(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.casefold())
                   if not unicodedata.combining(c))


def enc_json(obj):
    s = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    if len(s.encode("utf-8")) > MAX_JSON:
        raise ErreurBase("Dossier trop volumineux.")
    return s


def hash_catalogue():
    root = Path(__file__).resolve().parents[1] / "data"
    h = hashlib.sha256()
    for nom in ("carrieres.csv","sous_groupes.csv","grades.csv","echelons.csv",
                "avancements.csv","references_legales.csv","regles_references.csv"):
        h.update(nom.encode("ascii") + b"\0")
        h.update(hashlib.sha256((root / nom).read_bytes()).digest())
    return h.hexdigest()


class BaseDossiers:
    def __init__(self, chemin):
        self.chemin = str(chemin)
        if self.chemin != ":memory:":
            p = Path(chemin)
            p.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
            if p.is_symlink() or (p.exists() and not p.is_file()):
                raise ErreurBase("Emplacement de base invalide.")
            try:
                fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError:
                pass
            else:
                os.close(fd)
        self.conn = sqlite3.connect(self.chemin, timeout=5)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.execute("PRAGMA trusted_schema=OFF")
        self.conn.execute("PRAGMA secure_delete=ON")
        try:
            version = self.conn.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                if self.conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchone():
                    raise ErreurBase("Base inconnue : aucune modification effectuée.")
                self.conn.executescript("BEGIN IMMEDIATE;\n" + DDL + "\nCOMMIT;")
            elif version != SCHEMA:
                raise ErreurBase("Version de base non prise en charge.")
        except Exception:
            self.conn.close()
            raise

    def fermer(self):
        self.conn.close()

    @contextmanager
    def transaction(self):
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.conn.commit()
        except BaseException:
            self.conn.rollback()
            raise

    def enregistrer(self, entrees, fiche, resultat, pdf, xlsx, *, dossier_ouvert=None, parent_id=None, remplacer_id=None):
        matricule, nom, prenom = identite_valide(entrees)
        if dossier_ouvert is not None and dossier_ouvert != matricule:
            raise ErreurBase("Le matricule du dossier ouvert ne peut pas être modifié. Créez un nouveau dossier.")
        if not isinstance(pdf, bytes) or not pdf.startswith(b"%PDF-") or len(pdf)>MAX_EXPORT:
            raise ErreurBase("PDF invalide ou trop volumineux.")
        if not isinstance(xlsx, bytes) or not xlsx.startswith(b"PK") or len(xlsx)>MAX_EXPORT:
            raise ErreurBase("Excel invalide ou trop volumineux.")
        entrees = dict(entrees, matricule=matricule, nom=nom, prenom=prenom)
        j_entrees, j_fiche, j_resultat = map(enc_json, (entrees, fiche, resultat))
        with self.transaction():
            existe = self.conn.execute("SELECT 1 FROM dossiers WHERE matricule=?", (matricule,)).fetchone()
            if existe and dossier_ouvert is None:
                raise ErreurBase("Ce matricule existe déjà. Ouvrez le dossier enregistré pour créer une nouvelle révision.")
            if dossier_ouvert is not None and not existe:
                raise ErreurBase("Le dossier n'existe plus.")
            if not existe:
                self.conn.execute("INSERT INTO dossiers VALUES (?,?,?,?,?)",
                                  (matricule,nom,prenom,normaliser(nom),normaliser(prenom)))
            if parent_id is not None and not self.conn.execute(
                    "SELECT 1 FROM revisions WHERE matricule=? AND id=?", (matricule,parent_id)).fetchone():
                raise ErreurBase("La révision d'origine n'existe plus.")
            contenu = (datetime.now(timezone.utc).isoformat(timespec="seconds"),
                       "web-0.2/desktop-0.2.1", "2026-08-01", hash_catalogue(),
                       j_entrees,j_fiche,j_resultat,pdf,xlsx)
            if remplacer_id is not None:
                if dossier_ouvert != matricule or remplacer_id != parent_id:
                    raise ErreurBase("Seule la révision ouverte peut être remplacée.")
                # La révision conserve son identité et sa propre ascendance.
                # Les enfants ne désignent plus une copie exacte de leur parent.
                # Détacher ces liens, sans toucher à leur contenu sauvegardé.
                self.conn.execute("UPDATE revisions SET parent_id=NULL WHERE matricule=? AND parent_id=?",
                                  (matricule,remplacer_id))
                cur = self.conn.execute("""UPDATE revisions SET cree_utc=?,moteur=?,
                    reference_statutaire=?,hash_catalogue=?,entrees=?,fiche=?,resultat=?,pdf=?,xlsx=?
                    WHERE matricule=? AND id=?""", (*contenu,matricule,remplacer_id))
                if cur.rowcount != 1:
                    raise ErreurBase("Révision introuvable.")
                revision = remplacer_id
            else:
                cur = self.conn.execute("""INSERT INTO revisions
                    (matricule,parent_id,cree_utc,moteur,reference_statutaire,hash_catalogue,entrees,fiche,resultat,pdf,xlsx)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?)""", (matricule,parent_id,*contenu))
                revision = cur.lastrowid
            self.actualiser_identite(matricule)
            return revision

    def actualiser_identite(self, matricule):
        # La liste suit la dernière révision par numéro, y compris si une
        # révision plus ancienne est remplacée ou supprimée.
        r = self.conn.execute("SELECT entrees FROM revisions WHERE matricule=? ORDER BY id DESC LIMIT 1",
                              (matricule,)).fetchone()
        if r is not None:
            _,nom,prenom = identite_valide(json.loads(r["entrees"]))
            self.conn.execute("UPDATE dossiers SET nom=?,prenom=?,nom_recherche=?,prenom_recherche=? WHERE matricule=?",
                              (nom,prenom,normaliser(nom),normaliser(prenom),matricule))

    def supprimer_revision(self, matricule, revision):
        with self.transaction():
            r = self.conn.execute("SELECT parent_id FROM revisions WHERE matricule=? AND id=?",
                                  (matricule,revision)).fetchone()
            if r is None:
                raise ErreurBase("Révision introuvable.")
            if self.conn.execute("SELECT count(*) FROM revisions WHERE matricule=?",
                                 (matricule,)).fetchone()[0] <= 1:
                raise ErreurBase("Dernière révision : utilisez Supprimer le dossier.")
            self.conn.execute("UPDATE revisions SET parent_id=NULL WHERE matricule=? AND parent_id=?",
                              (matricule,revision))
            self.conn.execute("DELETE FROM revisions WHERE matricule=? AND id=?", (matricule,revision))
            self.actualiser_identite(matricule)

    def chercher(self, matricule="", nom="", prenom=""):
        # instr : recherche littérale, sans joker SQL ; paramètres liés.
        return [dict(r) for r in self.conn.execute("""
            SELECT d.matricule,d.nom,d.prenom,
                   (SELECT count(*) FROM revisions r WHERE r.matricule=d.matricule) AS nombre,
                   (SELECT max(id) FROM revisions r WHERE r.matricule=d.matricule) AS revision
            FROM dossiers d
            WHERE instr(d.matricule,?)>0 AND instr(d.nom_recherche,?)>0 AND instr(d.prenom_recherche,?)>0
            ORDER BY d.nom_recherche,d.prenom_recherche,d.matricule LIMIT 501
        """, (matricule.strip(),normaliser(nom.strip()),normaliser(prenom.strip())))]

    def revisions(self, matricule):
        return [dict(r) for r in self.conn.execute(
            "SELECT id,cree_utc,reference_statutaire FROM revisions WHERE matricule=? ORDER BY id DESC",(matricule,))]

    def ouvrir(self, matricule, revision):
        r = self.conn.execute("SELECT * FROM revisions WHERE matricule=? AND id=?",(matricule,revision)).fetchone()
        if r is None:
            raise ErreurBase("Révision introuvable.")
        d = dict(r)
        for cle in ("entrees","fiche","resultat"):
            d[cle] = json.loads(d[cle])
        if d["entrees"].get("matricule") != matricule or d["fiche"].get("format") != 1:
            raise ErreurBase("Format de révision inconnu ou incohérent.")
        identite_valide(d["entrees"])
        return d

    def supprimer(self, matricule):
        with self.transaction():
            self.conn.execute("DELETE FROM dossiers WHERE matricule=?",(matricule,))
