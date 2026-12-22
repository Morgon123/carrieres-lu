use crate::{
    engine::{catalogue_hash, text_valid, Career, Input, Person},
    presentation::Fiche,
};
use anyhow::{anyhow, bail, ensure, Result};
use chrono::Utc;
use rusqlite::{params, Connection, OptionalExtension, TransactionBehavior};
use serde::Serialize;
use std::{path::Path, time::Duration};
use unicode_normalization::{char::is_combining_mark, UnicodeNormalization};

#[derive(Clone, Debug)]
pub struct Revision {
    pub id: i64,
    pub numero: i64,
    pub description: String,
    pub cree_utc: String,
    pub modifie_utc: String,
}
#[derive(Clone, Debug)]
pub struct PersonRow {
    pub person: Person,
    pub count: i64,
}
#[derive(Clone, Debug)]
pub struct Archive {
    pub input: Input,
    pub fiche: Fiche,
    pub result: Career,
    pub pdf: Vec<u8>,
}
#[derive(Debug)]
pub struct DuplicateMatricule;
impl std::fmt::Display for DuplicateMatricule {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("Ce matricule existe déjà. Ouvrez la personne enregistrée.")
    }
}
impl std::error::Error for DuplicateMatricule {}
pub struct Db {
    conn: Connection,
}
fn normalize(s: &str) -> String {
    s.to_lowercase()
        .nfkd()
        .filter(|c| !is_combining_mark(*c))
        .collect()
}
fn timestamp() -> String {
    Utc::now().to_rfc3339_opts(chrono::SecondsFormat::Micros, false)
}
fn description(s: &str) -> Result<&str> {
    ensure!(
        text_valid(s, 200),
        "Description : 200 caractères maximum, sans caractères de contrôle."
    );
    Ok(s.trim())
}
fn json<T: Serialize>(v: &T) -> Result<String> {
    let s = serde_json::to_string(v)?;
    ensure!(s.len() <= 4 * 1024 * 1024, "Dossier trop volumineux.");
    Ok(s)
}
fn person_query(conn: &Connection, m: &str) -> Result<Person> {
    conn.query_row(
        "SELECT matricule,nom,prenom,naissance FROM dossiers WHERE matricule=?",
        [m],
        |r| {
            Ok(Person {
                matricule: r.get(0)?,
                nom: r.get(1)?,
                prenom: r.get(2)?,
                naissance: r.get(3)?,
            })
        },
    )
    .optional()?
    .ok_or_else(|| anyhow!("Personne introuvable."))
}
impl Db {
    pub fn open(path: &Path) -> Result<Self> {
        if path != Path::new(":memory:") {
            if let Some(p) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
                std::fs::create_dir_all(p)?;
            }
            if let Ok(meta) = std::fs::symlink_metadata(path) {
                ensure!(
                    meta.is_file() && !meta.file_type().is_symlink(),
                    "Emplacement de base invalide."
                );
            }
        }
        let mut conn = Connection::open(path)?;
        conn.busy_timeout(Duration::from_secs(5))?;
        conn.execute_batch(
            "PRAGMA foreign_keys=ON;PRAGMA trusted_schema=OFF;PRAGMA secure_delete=ON;",
        )?;
        let mut version: i32 = conn.query_row("PRAGMA user_version", [], |r| r.get(0))?;
        if version == 0 {
            let n: i64 = conn.query_row(
                "SELECT count(*) FROM sqlite_master WHERE type='table'",
                [],
                |r| r.get(0),
            )?;
            ensure!(n == 0, "Base inconnue : aucune modification effectuée.");
            let tx = conn.transaction_with_behavior(TransactionBehavior::Immediate)?;
            tx.execute_batch(include_str!("schema_v1.sql"))?;
            tx.commit()?;
            version = 1;
        }
        if version == 1 {
            if path != Path::new(":memory:") {
                let backup = path.with_extension(format!(
                    "sqlite3.avant-rust-v2-{}.bak",
                    Utc::now().timestamp_micros()
                ));
                ensure!(!backup.exists(), "Sauvegarde déjà existante.");
                let mut dest = Connection::open(&backup)?;
                {
                    let b = rusqlite::backup::Backup::new(&conn, &mut dest)?;
                    b.run_to_completion(25, Duration::from_millis(20), None)?;
                }
                let check: String = dest.query_row("PRAGMA quick_check", [], |r| r.get(0))?;
                ensure!(check == "ok", "Sauvegarde invalide.");
            }
            let tx = conn.transaction_with_behavior(TransactionBehavior::Immediate)?;
            tx.execute_batch("ALTER TABLE dossiers ADD COLUMN naissance TEXT NOT NULL DEFAULT ''; ALTER TABLE dossiers ADD COLUMN prochain_numero INTEGER NOT NULL DEFAULT 1 CHECK(prochain_numero>=1); ALTER TABLE revisions ADD COLUMN numero INTEGER NOT NULL DEFAULT 1 CHECK(numero>=1); ALTER TABLE revisions ADD COLUMN description TEXT NOT NULL DEFAULT '' CHECK(length(description)<=200); ALTER TABLE revisions ADD COLUMN modifie_utc TEXT NOT NULL DEFAULT '';")?;
            let ids = {
                let mut s = tx.prepare("SELECT matricule FROM dossiers")?;
                let rows = s
                    .query_map([], |r| r.get::<_, String>(0))?
                    .collect::<rusqlite::Result<Vec<_>>>()?;
                rows
            };
            for m in ids {
                let rr = {
                    let mut s = tx.prepare(
                        "SELECT id,entrees FROM revisions WHERE matricule=? ORDER BY id",
                    )?;
                    let rows = s
                        .query_map([&m], |r| Ok((r.get::<_, i64>(0)?, r.get::<_, String>(1)?)))?
                        .collect::<rusqlite::Result<Vec<_>>>()?;
                    rows
                };
                let latest = rr
                    .last()
                    .ok_or_else(|| anyhow!("Dossier ancien sans identité complète."))?;
                let input: Input = serde_json::from_str(&latest.1)?;
                let p = input.person()?;
                ensure!(p.matricule == m, "Identité incohérente.");
                for (i, (id, _)) in rr.iter().enumerate() {
                    tx.execute(
                        "UPDATE revisions SET numero=?,modifie_utc=cree_utc WHERE id=?",
                        params![i as i64 + 1, id],
                    )?;
                }
                tx.execute("UPDATE dossiers SET naissance=?,nom=?,prenom=?,nom_recherche=?,prenom_recherche=?,prochain_numero=? WHERE matricule=?",params![p.naissance,p.nom,p.prenom,normalize(&p.nom),normalize(&p.prenom),rr.len() as i64+1,m])?;
            }
            tx.execute_batch("CREATE UNIQUE INDEX revisions_numero ON revisions(matricule,numero); PRAGMA user_version=2;")?;
            let conflicts: i64 =
                tx.query_row("SELECT count(*) FROM pragma_foreign_key_check", [], |r| {
                    r.get(0)
                })?;
            ensure!(conflicts == 0, "Références invalides.");
            tx.commit()?;
            version = 2;
        }
        ensure!(version == 2, "Version de base non prise en charge.");
        Ok(Self { conn })
    }
    pub fn create_person(&mut self, v: &Input) -> Result<Person> {
        let p = v.person()?;
        let tx = self
            .conn
            .transaction_with_behavior(TransactionBehavior::Immediate)?;
        let exists = tx
            .query_row(
                "SELECT 1 FROM dossiers WHERE matricule=?",
                [&p.matricule],
                |r| r.get::<_, i32>(0),
            )
            .optional()?;
        ensure!(exists.is_none(), DuplicateMatricule);
        tx.execute("INSERT INTO dossiers(matricule,nom,prenom,nom_recherche,prenom_recherche,naissance,prochain_numero) VALUES (?,?,?,?,?,?,1)",params![p.matricule,p.nom,p.prenom,normalize(&p.nom),normalize(&p.prenom),p.naissance])?;
        tx.commit()?;
        Ok(p)
    }
    pub fn person(&self, m: &str) -> Result<Person> {
        person_query(&self.conn, m)
    }
    pub fn search(&self, m: &str, n: &str, p: &str) -> Result<Vec<PersonRow>> {
        let mut stmt=self.conn.prepare("SELECT d.matricule,d.nom,d.prenom,d.naissance,(SELECT count(*) FROM revisions r WHERE r.matricule=d.matricule) FROM dossiers d WHERE instr(d.matricule,?)>0 AND instr(d.nom_recherche,?)>0 AND instr(d.prenom_recherche,?)>0 ORDER BY d.nom_recherche,d.prenom_recherche,d.matricule LIMIT 501")?;
        let out = stmt
            .query_map(
                params![m.trim(), normalize(n.trim()), normalize(p.trim())],
                |r| {
                    Ok(PersonRow {
                        person: Person {
                            matricule: r.get(0)?,
                            nom: r.get(1)?,
                            prenom: r.get(2)?,
                            naissance: r.get(3)?,
                        },
                        count: r.get(4)?,
                    })
                },
            )?
            .collect::<rusqlite::Result<_>>()?;
        Ok(out)
    }
    pub fn revisions(&self, m: &str) -> Result<Vec<Revision>> {
        let mut s=self.conn.prepare("SELECT id,numero,description,cree_utc,modifie_utc FROM revisions WHERE matricule=? ORDER BY numero DESC")?;
        let rows = s
            .query_map([m], |r| {
                Ok(Revision {
                    id: r.get(0)?,
                    numero: r.get(1)?,
                    description: r.get(2)?,
                    cree_utc: r.get(3)?,
                    modifie_utc: r.get(4)?,
                })
            })?
            .collect::<rusqlite::Result<_>>()?;
        Ok(rows)
    }
    pub fn load(&self, m: &str, id: i64) -> Result<Archive> {
        let (i, f, r, p) = self
            .conn
            .query_row(
                "SELECT entrees,fiche,resultat,pdf FROM revisions WHERE matricule=? AND id=?",
                params![m, id],
                |r| {
                    Ok((
                        r.get::<_, String>(0)?,
                        r.get::<_, String>(1)?,
                        r.get::<_, String>(2)?,
                        r.get::<_, Vec<u8>>(3)?,
                    ))
                },
            )
            .optional()?
            .ok_or_else(|| anyhow!("Révision introuvable."))?;
        let a = Archive {
            input: serde_json::from_str(&i)?,
            fiche: serde_json::from_str(&f)?,
            result: serde_json::from_str(&r)?,
            pdf: p,
        };
        ensure!(
            a.input.person()?.matricule == m && a.fiche.format == 1,
            "Format de révision inconnu."
        );
        Ok(a)
    }
    pub fn save(
        &mut self,
        m: &str,
        a: &Archive,
        parent: Option<i64>,
        overwrite: bool,
        desc: &str,
    ) -> Result<i64> {
        let p = a.input.person()?;
        ensure!(m == p.matricule, "Enregistrez d'abord la personne.");
        let desc = description(desc)?;
        ensure!(
            a.pdf.starts_with(b"%PDF-") && a.pdf.len() <= 16 * 1024 * 1024,
            "PDF invalide."
        );
        let (i, f, r) = (json(&a.input)?, json(&a.fiche)?, json(&a.result)?);
        let tx = self
            .conn
            .transaction_with_behavior(TransactionBehavior::Immediate)?;
        ensure!(
            person_query(&tx, m)? == p,
            "Identité différente de la personne enregistrée."
        );
        if let Some(parent) = parent {
            let exists = tx
                .query_row(
                    "SELECT 1 FROM revisions WHERE matricule=? AND id=?",
                    params![m, parent],
                    |r| r.get::<_, i32>(0),
                )
                .optional()?;
            ensure!(exists.is_some(), "Révision d'origine introuvable.");
        }
        let now = timestamp();
        let h = catalogue_hash();
        // Schema v2 requires a non-null legacy blob. Never read or generate a workbook.
        let id = if overwrite {
            let id = parent.ok_or_else(|| anyhow!("Aucune révision ouverte."))?;
            tx.execute(
                "UPDATE revisions SET parent_id=NULL WHERE matricule=? AND parent_id=?",
                params![m, id],
            )?;
            tx.execute("UPDATE revisions SET modifie_utc=?,description=?,moteur=?,reference_statutaire=?,hash_catalogue=?,entrees=?,fiche=?,resultat=?,pdf=?,xlsx=X'' WHERE matricule=? AND id=?",params![now,desc,"rust-slint-0.1","2026-08-01",h,i,f,r,a.pdf,m,id])?;
            id
        } else {
            let num: i64 = tx.query_row(
                "SELECT prochain_numero FROM dossiers WHERE matricule=?",
                [m],
                |r| r.get(0),
            )?;
            tx.execute("INSERT INTO revisions(matricule,parent_id,numero,description,cree_utc,modifie_utc,moteur,reference_statutaire,hash_catalogue,entrees,fiche,resultat,pdf,xlsx) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,X'')",params![m,parent,num,desc,now,now,"rust-slint-0.1","2026-08-01",h,i,f,r,a.pdf])?;
            let id = tx.last_insert_rowid();
            tx.execute(
                "UPDATE dossiers SET prochain_numero=prochain_numero+1 WHERE matricule=?",
                [m],
            )?;
            id
        };
        tx.commit()?;
        Ok(id)
    }
    pub fn rename(&mut self, m: &str, id: i64, desc: &str) -> Result<()> {
        ensure!(
            self.conn.execute(
                "UPDATE revisions SET description=?,modifie_utc=? WHERE matricule=? AND id=?",
                params![description(desc)?, timestamp(), m, id]
            )? == 1,
            "Révision introuvable."
        );
        Ok(())
    }
    pub fn delete_revision(&mut self, m: &str, id: i64) -> Result<()> {
        let tx = self
            .conn
            .transaction_with_behavior(TransactionBehavior::Immediate)?;
        tx.execute(
            "UPDATE revisions SET parent_id=NULL WHERE matricule=? AND parent_id=?",
            params![m, id],
        )?;
        ensure!(
            tx.execute(
                "DELETE FROM revisions WHERE matricule=? AND id=?",
                params![m, id]
            )? == 1,
            "Révision introuvable."
        );
        tx.commit()?;
        Ok(())
    }
    pub fn delete_person(&mut self, m: &str) -> Result<()> {
        if self
            .conn
            .execute("DELETE FROM dossiers WHERE matricule=?", [m])?
            != 1
        {
            bail!("Personne introuvable.");
        }
        Ok(())
    }
}
