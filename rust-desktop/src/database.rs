use crate::{
    engine::{catalogue_hash, text_valid, Career, Input, Person},
    presentation::Fiche,
};
use anyhow::{anyhow, bail, ensure, Context, Result};
use chrono::Utc;
use rusqlite::{params, Connection, OptionalExtension, TransactionBehavior};
use serde::Serialize;
use std::{path::Path, time::Duration};
use unicode_normalization::{char::is_combining_mark, UnicodeNormalization};

#[derive(Clone, Debug)]
pub struct Revision {
    pub id: i64,
    pub numero: i64,
    pub statut: String,
    pub groupe: String,
    pub description: String,
    pub cree_utc: String,
    pub modifie_utc: String,
}
#[derive(Clone, Debug)]
pub struct PersonRow {
    pub person: Person,
    pub count: i64,
}
#[derive(Clone, Debug, Serialize, serde::Deserialize)]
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
    pub fn memory() -> Result<Self> {
        Self::initialize(Connection::open_in_memory()?, true)
    }

    pub(crate) fn encrypted(path: &Path, key: &[u8; 32], create: bool) -> Result<Self> {
        use rusqlite::{ffi, OpenFlags};
        use zeroize::Zeroizing;
        let info = std::fs::symlink_metadata(path).context(
            "Base chiffrée introuvable ou inaccessible. Conservez le coffre et vérifiez votre sauvegarde.",
        )?;
        ensure!(
            info.is_file() && (create || info.len() > 0),
            "Base chiffrée introuvable ou vide."
        );
        let conn = Connection::open_with_flags(
            path,
            OpenFlags::SQLITE_OPEN_READ_WRITE | OpenFlags::SQLITE_OPEN_NO_MUTEX,
        )?;
        ensure!(
            !conn.is_readonly("main")?,
            "Base en lecture seule. Vérifiez les droits d’écriture du dossier du coffre."
        );
        // SQLCipher raw key syntax. Pass bytes directly, never through an SQL
        // statement, log, process argument or connection string.
        let mut raw = Zeroizing::new([0u8; 67]);
        raw[..2].copy_from_slice(b"x'");
        data_encoding::HEXLOWER.encode_mut(key, &mut raw[2..66]);
        raw[66] = b'\'';
        // SAFETY: this live connection is exclusively owned here. SQLCipher
        // copies the 67 bytes during sqlite3_key.
        let rc = unsafe { ffi::sqlite3_key(conn.handle(), raw.as_ptr().cast(), 67) };
        ensure!(
            rc == ffi::SQLITE_OK,
            "Initialisation du chiffrement impossible."
        );
        let version: String = conn.query_row("PRAGMA cipher_version", [], |r| r.get(0))?;
        ensure!(!version.is_empty(), "SQLCipher indisponible.");
        conn.execute_batch("PRAGMA cipher_memory_security=ON;PRAGMA cipher_kdf_cache=OFF;")?;
        Self::initialize(conn, create)
    }

    fn initialize(mut conn: Connection, create: bool) -> Result<Self> {
        conn.busy_timeout(Duration::from_secs(5))?;
        conn.execute_batch("PRAGMA foreign_keys=ON;PRAGMA trusted_schema=OFF;PRAGMA secure_delete=ON;PRAGMA temp_store=MEMORY;PRAGMA synchronous=FULL;")?;
        if create {
            let tx = conn.transaction_with_behavior(TransactionBehavior::Immediate)?;
            tx.execute_batch(include_str!("schema.sql"))?;
            tx.commit()?;
        }
        let version: i32 = conn.query_row("PRAGMA user_version", [], |r| r.get(0))?;
        ensure!(version == 3, "Format de base chiffrée incompatible.");
        let db = Self { conn };
        db.minutes()?;
        Ok(db)
    }

    pub fn minutes(&self) -> Result<i32> {
        Ok(self
            .conn
            .query_row("SELECT minutes FROM settings WHERE id=1", [], |r| r.get(0))?)
    }
    pub fn set_minutes(&self, n: i32) -> Result<()> {
        self.conn
            .execute("UPDATE settings SET minutes=? WHERE id=1", [n])?;
        Ok(())
    }
    pub(crate) fn verify(&self) -> Result<()> {
        let integrity: String = self
            .conn
            .query_row("PRAGMA integrity_check", [], |r| r.get(0))?;
        ensure!(
            integrity == "ok"
                && !self
                    .conn
                    .prepare("PRAGMA cipher_integrity_check")?
                    .exists([])?
                && !self.conn.prepare("PRAGMA foreign_key_check")?.exists([])?,
            "Base endommagée."
        );
        Ok(())
    }

    pub(crate) fn snapshot(&self, write: impl FnOnce() -> Result<()>) -> Result<()> {
        // DELETE journalling + exclusive transaction: no pending WAL and no
        // concurrent writer while the encrypted file is being copied.
        let mode: String = self
            .conn
            .query_row("PRAGMA journal_mode", [], |r| r.get(0))?;
        ensure!(mode == "delete", "Mode de journal incompatible.");
        self.conn.execute_batch("BEGIN EXCLUSIVE")?;
        let result = write();
        self.conn.execute_batch("ROLLBACK")?;
        result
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
        // The Slint ListView displays only visible rows. Return all matches,
        // ordered deterministically even when several people share a name.
        let mut stmt = self.conn.prepare_cached(
            "SELECT d.matricule,d.nom,d.prenom,d.naissance,
            (SELECT count(*) FROM revisions r WHERE r.matricule=d.matricule)
            FROM dossiers d WHERE instr(d.matricule,?)>0
                AND instr(d.nom_recherche,?)>0 AND instr(d.prenom_recherche,?)>0
            ORDER BY d.nom_recherche,d.prenom_recherche,d.matricule",
        )?;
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
        let mut s = self.conn.prepare(
            "SELECT id, numero, description, cree_utc, modifie_utc,
                    json_extract(entrees, '$.statut'), json_extract(entrees, '$.groupe')
             FROM revisions WHERE matricule=? ORDER BY numero DESC",
        )?;
        let rows = s
            .query_map([m], |r| {
                Ok(Revision {
                    id: r.get(0)?,
                    numero: r.get(1)?,
                    description: r.get(2)?,
                    cree_utc: r.get(3)?,
                    modifie_utc: r.get(4)?,
                    statut: r.get(5)?,
                    groupe: r.get(6)?,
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
        let id = if overwrite {
            let id = parent.ok_or_else(|| anyhow!("Aucune révision ouverte."))?;
            tx.execute(
                "UPDATE revisions SET parent_id=NULL WHERE matricule=? AND parent_id=?",
                params![m, id],
            )?;
            tx.execute("UPDATE revisions SET modifie_utc=?,description=?,moteur=?,reference_statutaire=?,hash_catalogue=?,entrees=?,fiche=?,resultat=?,pdf=? WHERE matricule=? AND id=?",params![now,desc,"rust-slint-0.2","2026-08-01",h,i,f,r,a.pdf,m,id])?;
            id
        } else {
            let num: i64 = tx.query_row(
                "SELECT prochain_numero FROM dossiers WHERE matricule=?",
                [m],
                |r| r.get(0),
            )?;
            tx.execute("INSERT INTO revisions(matricule,parent_id,numero,description,cree_utc,modifie_utc,moteur,reference_statutaire,hash_catalogue,entrees,fiche,resultat,pdf) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",params![m,parent,num,desc,now,now,"rust-slint-0.2","2026-08-01",h,i,f,r,a.pdf])?;
            let id = tx.last_insert_rowid();
            tx.execute(
                "UPDATE dossiers SET prochain_numero=prochain_numero+1 WHERE matricule=?",
                [m],
            )?;
            id
        };
        #[cfg(test)]
        audit::interrupt("save", Some(&tx))?;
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

#[cfg(test)]
pub(crate) mod audit;
