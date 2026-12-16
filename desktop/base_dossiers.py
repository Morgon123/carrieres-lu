"""Persistance locale explicite : dossiers uniques et révisions enregistrées explicitement.

Aucun accès réseau. Une révision conserve ses entrées, sa présentation, le
résultat structuré et les deux documents effectivement produits. Le catalogue
historique éditable et le rendu de fiches modifiées seront ajoutés séparément.
"""
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import sqlite3
import tempfile
import unicodedata

from desktop.service import identite_valide

SCHEMA = 2
MAX_JSON = 4 * 1024 * 1024
MAX_EXPORT = 16 * 1024 * 1024

DDL_V1 = """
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


IDENTITE = ("matricule", "nom", "prenom", "naissance")


def identite_personne(v):
    matricule, nom, prenom = identite_valide(v)
    try:
        naissance = date.fromisoformat(v["naissance"])
        if naissance.isoformat() != v["naissance"]:
            raise ValueError()
    except (ValueError,TypeError,KeyError):
        raise ErreurBase("Date de naissance obligatoire et valide (JJ-MM-AAAA).") from None
    return dict(matricule=matricule, nom=nom, prenom=prenom, naissance=naissance.isoformat())


def maintenant():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def description_valide(texte):
    if not isinstance(texte,str) or len(texte)>200 or any(ord(c)<32 or 127<=ord(c)<=159 for c in texte):
        raise ErreurBase("Description : 200 caractères maximum, sans caractères de contrôle.")
    return texte.strip()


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
                self.conn.executescript("BEGIN IMMEDIATE;\n" + DDL_V1 + "\nCOMMIT;")
                self.migrer_v1(sauvegarder=False)
            elif version == 1:
                self.migrer_v1(sauvegarder=True)
            elif version != SCHEMA:
                raise ErreurBase("Version de base non prise en charge.")
        except Exception:
            self.conn.close()
            raise

    def migrer_v1(self, *, sauvegarder):
        # Sauvegarde SQLite cohérente, permissions privées, sans écrasement.
        # Les dates historiques déjà remplacées par v1 ne sont pas récupérables.
        if sauvegarder and self.chemin != ":memory:":
            p = Path(self.chemin)
            fd, nom = tempfile.mkstemp(prefix=p.name+".avant-v2-",suffix=".bak",dir=p.parent)
            os.close(fd)
            copie = None
            try:
                copie = sqlite3.connect(nom)
                self.conn.backup(copie)
                if copie.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                    raise ErreurBase("Sauvegarde de migration invalide.")
            except Exception:
                if copie is not None:
                    copie.close()
                    copie = None
                Path(nom).unlink(missing_ok=True)
                raise
            finally:
                if copie is not None:
                    copie.close()
        with self.transaction():
            if self.conn.execute("PRAGMA user_version").fetchone()[0] != 1:
                raise ErreurBase("La base a changé pendant la migration.")
            self.conn.execute("ALTER TABLE dossiers ADD COLUMN naissance TEXT NOT NULL DEFAULT ''")
            self.conn.execute("ALTER TABLE dossiers ADD COLUMN prochain_numero INTEGER NOT NULL DEFAULT 1 CHECK(prochain_numero>=1)")
            self.conn.execute("ALTER TABLE revisions ADD COLUMN numero INTEGER NOT NULL DEFAULT 1 CHECK(numero>=1)")
            self.conn.execute("ALTER TABLE revisions ADD COLUMN description TEXT NOT NULL DEFAULT '' CHECK(length(description)<=200)")
            self.conn.execute("ALTER TABLE revisions ADD COLUMN modifie_utc TEXT NOT NULL DEFAULT ''")
            for d in self.conn.execute("SELECT matricule FROM dossiers").fetchall():
                m = d["matricule"]
                lignes = self.conn.execute("SELECT id,entrees FROM revisions WHERE matricule=? ORDER BY id",(m,)).fetchall()
                if not lignes:
                    raise ErreurBase("Dossier ancien sans identité complète : migration annulée.")
                identite = identite_personne(json.loads(lignes[-1]["entrees"]))
                if identite["matricule"] != m:
                    raise ErreurBase("Identité ancienne incohérente : migration annulée.")
                for numero,r in enumerate(lignes,1):
                    self.conn.execute("UPDATE revisions SET numero=?,modifie_utc=cree_utc WHERE id=?",(numero,r["id"]))
                self.conn.execute("""UPDATE dossiers SET naissance=?,nom=?,prenom=?,nom_recherche=?,
                    prenom_recherche=?,prochain_numero=? WHERE matricule=?""",
                    (identite["naissance"],identite["nom"],identite["prenom"],
                     normaliser(identite["nom"]),normaliser(identite["prenom"]),len(lignes)+1,m))
            self.conn.execute("CREATE UNIQUE INDEX revisions_numero ON revisions(matricule,numero)")
            if self.conn.execute("PRAGMA foreign_key_check").fetchall():
                raise ErreurBase("Références invalides : migration annulée.")
            self.conn.execute("PRAGMA user_version=2")

    def creer_personne(self, v):
        p = identite_personne(v)
        with self.transaction():
            if self.conn.execute("SELECT 1 FROM dossiers WHERE matricule=?",(p["matricule"],)).fetchone():
                raise ErreurBase("Ce matricule existe déjà. Ouvrez la personne enregistrée.")
            self.conn.execute("""INSERT INTO dossiers
                (matricule,nom,prenom,nom_recherche,prenom_recherche,naissance,prochain_numero)
                VALUES (?,?,?,?,?,?,1)""",
                (p["matricule"],p["nom"],p["prenom"],normaliser(p["nom"]),normaliser(p["prenom"]),p["naissance"]))
        return p

    def personne(self, matricule):
        r = self.conn.execute("SELECT matricule,nom,prenom,naissance FROM dossiers WHERE matricule=?",
                              (matricule,)).fetchone()
        if r is None:
            raise ErreurBase("Personne introuvable.")
        return dict(r)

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

    def enregistrer(self, entrees, fiche, resultat, pdf, xlsx, *, dossier_ouvert=None, parent_id=None,
                    remplacer_id=None, description=None):
        p = identite_personne(entrees)
        matricule = p["matricule"]
        if dossier_ouvert != matricule:
            raise ErreurBase("Enregistrez d'abord la personne, puis sa carrière.")
        if not isinstance(pdf, bytes) or not pdf.startswith(b"%PDF-") or len(pdf)>MAX_EXPORT:
            raise ErreurBase("PDF invalide ou trop volumineux.")
        if not isinstance(xlsx, bytes) or not xlsx.startswith(b"PK") or len(xlsx)>MAX_EXPORT:
            raise ErreurBase("Excel invalide ou trop volumineux.")
        entrees = dict(entrees, **p)
        j_entrees, j_fiche, j_resultat = map(enc_json, (entrees, fiche, resultat))
        with self.transaction():
            personne = self.personne(matricule)
            if personne != p:
                raise ErreurBase("Les données personnelles ne correspondent pas à la personne enregistrée.")
            if parent_id is not None and not self.conn.execute(
                    "SELECT 1 FROM revisions WHERE matricule=? AND id=?", (matricule,parent_id)).fetchone():
                raise ErreurBase("La révision d'origine n'existe plus.")
            horodatage = maintenant()
            contenu = ("web-0.2/desktop-0.3", "2026-08-01", hash_catalogue(),
                       j_entrees,j_fiche,j_resultat,pdf,xlsx)
            if remplacer_id is not None:
                if remplacer_id != parent_id:
                    raise ErreurBase("Seule la révision ouverte peut être remplacée.")
                r = self.conn.execute("SELECT description FROM revisions WHERE matricule=? AND id=?",
                                      (matricule,remplacer_id)).fetchone()
                if r is None:
                    raise ErreurBase("Révision introuvable.")
                libelle = r["description"] if description is None else description_valide(description)
                self.conn.execute("UPDATE revisions SET parent_id=NULL WHERE matricule=? AND parent_id=?",
                                  (matricule,remplacer_id))
                self.conn.execute("""UPDATE revisions SET modifie_utc=?,description=?,moteur=?,
                    reference_statutaire=?,hash_catalogue=?,entrees=?,fiche=?,resultat=?,pdf=?,xlsx=?
                    WHERE matricule=? AND id=?""", (horodatage,libelle,*contenu,matricule,remplacer_id))
                revision = remplacer_id
            else:
                numero = self.conn.execute("SELECT prochain_numero FROM dossiers WHERE matricule=?",
                                            (matricule,)).fetchone()[0]
                libelle = description_valide(description or "")
                cur = self.conn.execute("""INSERT INTO revisions
                    (matricule,parent_id,numero,description,cree_utc,modifie_utc,moteur,
                     reference_statutaire,hash_catalogue,entrees,fiche,resultat,pdf,xlsx)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (matricule,parent_id,numero,libelle,horodatage,horodatage,*contenu))
                revision = cur.lastrowid
                self.conn.execute("UPDATE dossiers SET prochain_numero=prochain_numero+1 WHERE matricule=?",(matricule,))
            return revision

    def renommer_revision(self, matricule, revision, description):
        libelle = description_valide(description)
        with self.transaction():
            cur = self.conn.execute("UPDATE revisions SET description=?,modifie_utc=? WHERE matricule=? AND id=?",
                                    (libelle,maintenant(),matricule,revision))
            if cur.rowcount != 1:
                raise ErreurBase("Révision introuvable.")

    def supprimer_revision(self, matricule, revision):
        with self.transaction():
            r = self.conn.execute("SELECT parent_id FROM revisions WHERE matricule=? AND id=?",
                                  (matricule,revision)).fetchone()
            if r is None:
                raise ErreurBase("Révision introuvable.")
            self.conn.execute("UPDATE revisions SET parent_id=NULL WHERE matricule=? AND parent_id=?",
                              (matricule,revision))
            self.conn.execute("DELETE FROM revisions WHERE matricule=? AND id=?", (matricule,revision))

    def chercher(self, matricule="", nom="", prenom=""):
        # instr : recherche littérale, sans joker SQL ; paramètres liés.
        return [dict(r) for r in self.conn.execute("""
            SELECT d.matricule,d.nom,d.prenom,d.naissance,
                   (SELECT count(*) FROM revisions r WHERE r.matricule=d.matricule) AS nombre,
                   (SELECT id FROM revisions r WHERE r.matricule=d.matricule ORDER BY numero DESC LIMIT 1) AS revision
            FROM dossiers d
            WHERE instr(d.matricule,?)>0 AND instr(d.nom_recherche,?)>0 AND instr(d.prenom_recherche,?)>0
            ORDER BY d.nom_recherche,d.prenom_recherche,d.matricule LIMIT 501
        """, (matricule.strip(),normaliser(nom.strip()),normaliser(prenom.strip())))]

    def revisions(self, matricule):
        return [dict(r) for r in self.conn.execute(
            "SELECT id,numero,description,cree_utc,modifie_utc,reference_statutaire FROM revisions WHERE matricule=? ORDER BY numero DESC",(matricule,))]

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
