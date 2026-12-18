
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
