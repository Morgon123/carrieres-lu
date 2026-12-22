CREATE TABLE dossiers (
    matricule TEXT PRIMARY KEY NOT NULL CHECK(typeof(matricule)='text' AND
        length(matricule)=13 AND matricule NOT GLOB '*[^0-9]*'),
    nom TEXT NOT NULL CHECK(length(trim(nom)) BETWEEN 1 AND 100),
    prenom TEXT NOT NULL CHECK(length(trim(prenom)) BETWEEN 1 AND 100),
    nom_recherche TEXT NOT NULL,
    prenom_recherche TEXT NOT NULL,
    naissance TEXT NOT NULL,
    prochain_numero INTEGER NOT NULL DEFAULT 1 CHECK(prochain_numero >= 1)
);
CREATE TABLE revisions (
    id INTEGER PRIMARY KEY,
    matricule TEXT NOT NULL REFERENCES dossiers(matricule) ON DELETE CASCADE,
    parent_id INTEGER,
    numero INTEGER NOT NULL CHECK(numero >= 1),
    description TEXT NOT NULL CHECK(length(description) <= 200),
    cree_utc TEXT NOT NULL,
    modifie_utc TEXT NOT NULL,
    moteur TEXT NOT NULL,
    reference_statutaire TEXT NOT NULL,
    hash_catalogue TEXT NOT NULL,
    entrees TEXT NOT NULL,
    fiche TEXT NOT NULL,
    resultat TEXT NOT NULL,
    pdf BLOB NOT NULL,
    UNIQUE(matricule,id),
    UNIQUE(matricule,numero),
    FOREIGN KEY(matricule,parent_id) REFERENCES revisions(matricule,id)
        DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX revisions_dossier ON revisions(matricule,id DESC);
CREATE TABLE settings (
    id INTEGER PRIMARY KEY CHECK(id=1),
    minutes INTEGER NOT NULL CHECK(minutes IN (1,5,10,15,30,60))
);
INSERT INTO settings VALUES (1,15);
PRAGMA user_version=3;
