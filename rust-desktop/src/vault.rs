//! A versioned key envelope and SQLCipher database. Only the envelope points
//! to the live generation; replace it last, after verifying the new file.
use crate::database::Db;
use anyhow::{anyhow, ensure, Context, Result};
use argon2::{Algorithm, Argon2, Params, Version};
use chacha20poly1305::{
    aead::{rand_core::RngCore, Aead, OsRng, Payload},
    KeyInit, XChaCha20Poly1305,
};
use data_encoding::{BASE32_NOPAD, HEXLOWER};
use hkdf::Hkdf;
use hmac::{Hmac, Mac};
use serde::{Deserialize, Serialize};
use sha2::Sha256;
use std::{
    fs::{self, File},
    io::{Read, Seek, SeekFrom, Write},
    path::{Path, PathBuf},
};
use tempfile::NamedTempFile;
use zeroize::Zeroizing;

type Key = Zeroizing<[u8; 32]>;
type Auth = Hmac<Sha256>;
const MAGIC: &[u8; 8] = b"CLU-BK01";
const ACCESS: &str = "acces.json";
const MAX_HEADER: usize = 8192;
// SQLite file format §1.4. The bundled Windows and Unix VFS implementations
// never store data in these 512 bytes, even with SQLCipher.
const LOCK_OFFSET: u64 = 1 << 30;
const LOCK_BYTES: u64 = 512;
const INVALID: &str = "Mot de passe ou clé incorrecte, ou données endommagées.";

fn random<const N: usize>() -> Result<Zeroizing<[u8; N]>> {
    let mut bytes = Zeroizing::new([0; N]);
    OsRng
        .try_fill_bytes(bytes.as_mut())
        .map_err(|_| anyhow!("Générateur aléatoire indisponible."))?;
    Ok(bytes)
}
fn derive(material: &[u8], label: &[u8]) -> Key {
    let mut out = Key::default();
    Hkdf::<Sha256>::new(None, material)
        .expand(label, out.as_mut())
        .expect("32-byte HKDF output");
    out
}
pub fn check_password(p: &str) -> Result<()> {
    ensure!(
        p.trim().chars().count() >= 12 && p.len() <= 1024,
        "Choisissez une phrase de passe d’au moins 12 caractères (1 024 octets maximum)."
    );
    Ok(())
}
fn password_key(password: &str, salt: &[u8; 16]) -> Result<Key> {
    ensure!(password.len() <= 1024, "Mot de passe trop long.");
    // Envelope format 1 fixes these parameters; files cannot request more memory.
    let params = Params::new(65536, 3, 1, Some(32)).expect("Argon2id parameters");
    let mut key = Key::default();
    Argon2::new(Algorithm::Argon2id, Version::V0x13, params)
        .hash_password_into(password.as_bytes(), salt, key.as_mut())
        .map_err(|_| anyhow!("Dérivation de clé impossible."))?;
    Ok(key)
}
pub fn recovery_code() -> Result<Zeroizing<String>> {
    let bytes = random::<20>()?;
    let encoded = Zeroizing::new(BASE32_NOPAD.encode(&*bytes));
    let mut text = Zeroizing::new(String::with_capacity(39));
    for (i, c) in encoded.chars().enumerate() {
        if i > 0 && i % 4 == 0 {
            text.push('-');
        }
        text.push(c);
    }
    Ok(text)
}
fn recovery_key(text: &str) -> Result<Key> {
    let normalized = Zeroizing::new(
        text.chars()
            .filter(|c| !c.is_whitespace() && *c != '-')
            .map(|c| c.to_ascii_uppercase())
            .collect::<String>(),
    );
    ensure!(
        normalized.len() == 32,
        "La clé de récupération comporte 8 groupes de 4 caractères."
    );
    let bytes = Zeroizing::new(
        BASE32_NOPAD
            .decode(normalized.as_bytes())
            .map_err(|_| anyhow!(INVALID))?,
    );
    Ok(derive(&bytes, b"CLU/recovery/v1"))
}
#[derive(Clone, Serialize, Deserialize)]
pub struct Sealed {
    nonce: [u8; 24],
    data: Vec<u8>,
}
impl Sealed {
    fn new(secret: &[u8], key: &Key, context: &[u8]) -> Result<Self> {
        let nonce = *random()?;
        let data = XChaCha20Poly1305::new((&**key).into())
            .encrypt(
                (&nonce).into(),
                Payload {
                    msg: secret,
                    aad: context,
                },
            )
            .map_err(|_| anyhow!("Chiffrement impossible."))?;
        Ok(Self { nonce, data })
    }
    fn open(&self, key: &Key, context: &[u8]) -> Result<Zeroizing<Vec<u8>>> {
        XChaCha20Poly1305::new((&**key).into())
            .decrypt(
                (&self.nonce).into(),
                Payload {
                    msg: &self.data,
                    aad: context,
                },
            )
            .map(Zeroizing::new)
            .map_err(|_| anyhow!(INVALID))
    }
}
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Header {
    version: u8,
    generation: [u8; 16],
    salt: [u8; 16],
    password: Sealed,
    recovery: Sealed,
}
impl Header {
    fn parse(bytes: &[u8]) -> Result<Self> {
        ensure!(bytes.len() <= MAX_HEADER, "En-tête trop volumineux.");
        let h: Self = serde_json::from_slice(bytes).context("Fichier d’accès invalide.")?;
        ensure!(
            h.version == 1 && h.password.data.len() == 48 && h.recovery.data.len() == 48,
            "Format de coffre inconnu."
        );
        Ok(h)
    }
    fn path(&self, dir: &Path) -> PathBuf {
        dir.join(format!("{}.db", HEXLOWER.encode(&self.generation)))
    }
    fn commit(&self, dir: &Path) -> Result<()> {
        let mut file = NamedTempFile::new_in(dir)?;
        serde_json::to_writer(&mut file, self)?;
        file.as_file().sync_all()?;
        file.persist(dir.join(ACCESS))?;
        Ok(())
    }
    fn unlock(&self, secret: &str, recover: bool) -> Result<Key> {
        let bytes = if recover {
            self.recovery
                .open(&recovery_key(secret)?, b"CLU/slot/recovery/v1")?
        } else {
            self.password
                .open(&password_key(secret, &self.salt)?, b"CLU/slot/password/v1")?
        };
        let mut key = Key::default();
        ensure!(bytes.len() == 32, INVALID);
        key.copy_from_slice(&bytes);
        Ok(key)
    }
    fn set_password(&mut self, master: &Key, password: &str) -> Result<()> {
        check_password(password)?;
        self.salt = *random()?;
        self.password = Sealed::new(
            &**master,
            &password_key(password, &self.salt)?,
            b"CLU/slot/password/v1",
        )?;
        Ok(())
    }
}

pub struct Vault {
    pub db: Db,
    dir: PathBuf,
    header: Header,
    master: Key,
    _lease: File,
}
fn lease(dir: &Path) -> Result<File> {
    fs::create_dir_all(dir)?;
    let f = File::options()
        .create(true)
        .truncate(false)
        .read(true)
        .write(true)
        .open(dir.join("session.lock"))?;
    f.try_lock()
        .context("Fermez l’autre instance de Carrières LU avant de continuer.")?;
    Ok(f)
}
fn load(dir: &Path) -> Result<Header> {
    let mut buf = Vec::new();
    File::open(dir.join(ACCESS))
        .context("Fichier d’accès acces.json manquant ou inaccessible.")?
        .take(MAX_HEADER as u64 + 1)
        .read_to_end(&mut buf)?;
    Header::parse(&buf)
}
impl Vault {
    pub fn exists(dir: &Path) -> bool {
        dir.join(ACCESS).exists()
    }
    // A missing header is not evidence that the vault directory is empty.
    // Check once for the welcome screen, then again under the exclusive lease.
    pub fn check_new(dir: &Path) -> Result<()> {
        if !dir.try_exists()? {
            return Ok(());
        }
        for item in fs::read_dir(dir)? {
            let item = item?;
            ensure!(item.file_name() != ACCESS, "Un coffre existe déjà.");
            ensure!(!item.path().extension().is_some_and(|ext|ext.eq_ignore_ascii_case("db")),
                "Une base chiffrée existe sans fichier d’accès acces.json. Conservez le dossier du coffre. Remettez le fichier d’accès correspondant en place ou restaurez une sauvegarde .clubak.");
        }
        Ok(())
    }
    pub fn create(dir: &Path, password: &str, code: &str) -> Result<Self> {
        let lock = lease(dir)?;
        Self::check_new(dir)?;
        check_password(password)?;
        let master = random::<32>()?;
        let salt = *random()?;
        let header = Header {
            version: 1,
            generation: *random()?,
            salt,
            password: Sealed::new(
                &*master,
                &password_key(password, &salt)?,
                b"CLU/slot/password/v1",
            )?,
            recovery: Sealed::new(&*master, &recovery_key(code)?, b"CLU/slot/recovery/v1")?,
        };
        // Own only the newly created file. Normal errors (including a full
        // disk) must not leave a partial database blocking the next attempt.
        let path = header.path(dir);
        File::create_new(&path)?;
        let mut pending = tempfile::TempPath::try_from_path(path)?;
        let db = Db::encrypted(&pending, &derive(&*master, b"CLU/sqlcipher/v1"), true)?;
        db.verify()?;
        header.commit(dir)?;
        pending.disable_cleanup(true);
        Ok(Self {
            db,
            dir: dir.into(),
            header,
            master,
            _lease: lock,
        })
    }
    fn open(dir: &Path, credential: &str, recover: bool) -> Result<Self> {
        let lock = lease(dir)?;
        let header = load(dir)?;
        let master = header.unlock(credential, recover)?;
        let db = Db::encrypted(
            &header.path(dir),
            &derive(&*master, b"CLU/sqlcipher/v1"),
            false,
        )?;
        Ok(Self {
            db,
            dir: dir.into(),
            header,
            master,
            _lease: lock,
        })
    }
    pub fn unlock(dir: &Path, password: &str) -> Result<Self> {
        Self::open(dir, password, false)
    }
    pub fn recover(dir: &Path, code: &str, password: &str) -> Result<Self> {
        let mut v = Self::open(dir, code, true)?;
        v.change_secret(password)?;
        Ok(v)
    }
    fn change_secret(&mut self, password: &str) -> Result<()> {
        let mut header = self.header.clone();
        header.set_password(&self.master, password)?;
        header.commit(&self.dir)?;
        self.header = header;
        Ok(())
    }
    pub fn authenticate(&self, current: &str) -> Result<()> {
        self.header.unlock(current, false)?;
        Ok(())
    }
    pub fn change_password(&mut self, current: &str, password: &str) -> Result<()> {
        self.authenticate(current)?;
        self.change_secret(password)
    }
    pub fn renew(&mut self, current: &str, code: &str) -> Result<()> {
        self.authenticate(current)?;
        let mut h = self.header.clone();
        h.recovery = Sealed::new(&*self.master, &recovery_key(code)?, b"CLU/slot/recovery/v1")?;
        h.commit(&self.dir)?;
        self.header = h;
        Ok(())
    }
    pub fn seal_draft(&self, bytes: &[u8]) -> Result<Sealed> {
        Sealed::new(
            bytes,
            &derive(&*self.master, b"CLU/draft/v1"),
            &self.header.generation,
        )
    }
    pub fn read_draft(&self, draft: &Sealed) -> Result<Zeroizing<Vec<u8>>> {
        draft.open(
            &derive(&*self.master, b"CLU/draft/v1"),
            &self.header.generation,
        )
    }
    // A portable backup contains the two wrapped keys and the SQLCipher
    // ciphertext. Authenticate the complete stream, including its length.
    pub fn backup(&self, path: &Path) -> Result<()> {
        ensure!(
            path.extension()
                .is_some_and(|s| s.eq_ignore_ascii_case("clubak")),
            "Choisissez un fichier .clubak."
        );
        let mut out = NamedTempFile::new_in(path.parent().context("Dossier requis.")?)?;
        let header = serde_json::to_vec(&self.header)?;
        let mut mac = backup_mac(&self.master);
        self.db.snapshot(|| {
            let mut input = File::open(self.header.path(&self.dir))?;
            let length = input.metadata()?.len();
            for field in [
                MAGIC.as_slice(),
                &(header.len() as u32).to_le_bytes(),
                header.as_slice(),
                &length.to_le_bytes(),
            ] {
                out.write_all(field)?;
                mac.update(field);
            }
            copy_database(&mut input, length, LOCK_OFFSET, &mut out, &mut mac)?;
            out.write_all(&mac.finalize().into_bytes())?;
            out.as_file().sync_all()?;
            Ok(())
        })?;
        out.persist(path)?;
        Ok(())
    }
    /// The caller must be authenticated to replace an existing vault. Preserve
    /// the current generation in a separate encrypted backup before switching.
    pub fn restore(
        dir: &Path,
        source: &Path,
        credential: &str,
        recover: bool,
        existing: Option<&Self>,
    ) -> Result<Option<PathBuf>> {
        let _lock = if let Some(old) = existing {
            ensure!(old.dir == dir, "Dossier de restauration incorrect.");
            None
        } else {
            let lock = lease(dir)?;
            ensure!(
                !dir.join(ACCESS).try_exists()?,
                "Déverrouillez le coffre existant pour le remplacer."
            );
            Some(lock)
        };
        let mut input = File::open(source)?;
        let mut magic = [0; 8];
        input.read_exact(&mut magic)?;
        ensure!(
            &magic == MAGIC,
            "Ce fichier n’est pas une sauvegarde Carrières LU."
        );
        let mut n = [0; 4];
        input.read_exact(&mut n)?;
        let size = u32::from_le_bytes(n) as usize;
        ensure!(size <= MAX_HEADER, "En-tête de sauvegarde invalide.");
        let mut buf = vec![0; size];
        input.read_exact(&mut buf)?;
        let mut h = Header::parse(&buf)?;
        let mut len = [0; 8];
        input.read_exact(&mut len)?;
        let length = u64::from_le_bytes(len);
        ensure!(
            length > 0 && length == input.metadata()?.len().saturating_sub(52 + size as u64),
            "Sauvegarde incomplète."
        );
        let master = h.unlock(credential, recover)?;
        let mut mac = backup_mac(&master);
        for field in [
            magic.as_slice(),
            n.as_slice(),
            buf.as_slice(),
            len.as_slice(),
        ] {
            mac.update(field);
        }
        let mut tmp = NamedTempFile::new_in(dir)?;
        transfer(&mut input, length, &mut tmp, &mut mac)?;
        let mut tag = [0; 32];
        input.read_exact(&mut tag)?;
        mac.verify_slice(&tag)
            .map_err(|_| anyhow!("Sauvegarde altérée."))?;
        tmp.as_file().sync_all()?;
        let temp = tmp.into_temp_path();
        Db::encrypted(&temp, &derive(&*master, b"CLU/sqlcipher/v1"), false)?.verify()?;
        let previous = if let Some(old) = existing {
            let path = dir.join(format!(
                "avant-restauration-{}.clubak",
                chrono::Utc::now().timestamp_micros()
            ));
            old.backup(&path)?;
            Some(path)
        } else {
            None
        };
        h.generation = *random()?;
        let destination = h.path(dir);
        temp.persist_noclobber(&destination)?;
        #[cfg(test)]
        crate::database::audit::interrupt("restore", None)?;
        if let Err(e) = h.commit(dir) {
            // Only our unpublished generation can be removed. The previous
            // access file and its database have never been modified.
            let _ = fs::remove_file(destination);
            return Err(e);
        }
        Ok(previous)
    }
    pub fn database_path(&self) -> PathBuf {
        self.header.path(&self.dir)
    }
}
fn backup_mac(master: &Key) -> Auth {
    <Auth as Mac>::new_from_slice(&*derive(&**master, b"CLU/backup/v1")).expect("HMAC key")
}
fn copy_database(
    input: &mut (impl Read + Seek),
    length: u64,
    lock_offset: u64,
    output: &mut impl Write,
    mac: &mut Auth,
) -> Result<()> {
    transfer(input, length.min(lock_offset), output, mac)?;
    if length > lock_offset {
        // Windows blocks a second handle from reading the exclusive lock.
        // Keep the transaction open and preserve the original page offsets.
        // The entire output, including this empty region, is authenticated.
        let resume = lock_offset + LOCK_BYTES;
        ensure!(length >= resume, "Base chiffrée incomplète.");
        input.seek(SeekFrom::Start(resume))?;
        transfer(&mut std::io::repeat(0), LOCK_BYTES, output, mac)?;
        transfer(input, length - resume, output, mac)?;
    }
    Ok(())
}
fn transfer(
    input: &mut impl Read,
    mut remaining: u64,
    output: &mut impl Write,
    mac: &mut Auth,
) -> Result<()> {
    let mut block = [0; 65536];
    while remaining > 0 {
        let n = remaining.min(block.len() as u64) as usize;
        input.read_exact(&mut block[..n])?;
        mac.update(&block[..n]);
        output.write_all(&block[..n])?;
        remaining -= n as u64;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        database::Archive,
        engine::{Input, Ref},
        exports, presentation,
    };

    #[test]
    fn backup_preserves_offsets_and_authenticates_the_lock_region() -> Result<()> {
        use std::io::Cursor;
        let key = Zeroizing::new([0; 32]);
        let offset = 65_539;
        for length in [offset - 1, offset, offset + LOCK_BYTES + 70000] {
            let mut expected = vec![0x73; length as usize];
            let mut input = Cursor::new(expected.clone());
            if length > offset {
                expected[offset as usize..(offset + LOCK_BYTES) as usize].fill(0);
            }
            let mut out = Vec::new();
            let mut mac = backup_mac(&key);
            copy_database(&mut input, length, offset, &mut out, &mut mac)?;
            assert_eq!(out, expected);
            let mut check = backup_mac(&key);
            check.update(&expected);
            check.verify_slice(&mac.finalize().into_bytes())?;
        }
        let mut short = Cursor::new([0; 10]);
        assert!(copy_database(
            &mut short,
            11,
            offset,
            &mut Vec::new(),
            &mut backup_mac(&key)
        )
        .is_err());
        Ok(())
    }

    // Generated by the unmodified 0.2.0 binary's Rust library with fictional data.
    #[test]
    fn encrypted_v020_vault_and_backup() -> Result<()> {
        const OLD: &[u8] = include_bytes!("../tests/fixtures/v020.clubak");
        let temp = tempfile::tempdir()?;
        let root = temp.path().join("original");
        fs::create_dir(&root)?;
        // The v1 backup embeds the original header and database byte-for-byte.
        // Test a direct upgrade independently of the restore implementation.
        let n = u32::from_le_bytes(OLD[8..12].try_into()?) as usize;
        let header = &OLD[12..12 + n];
        fs::write(root.join(ACCESS), header)?;
        fs::write(
            Header::parse(header)?.path(&root),
            &OLD[20 + n..OLD.len() - 32],
        )?;
        let password = "Test uniquement 0.2.0";
        let m = "0000000000001";
        let mut v = Vault::unlock(&root, password)?;
        let rows = v.db.revisions(m)?;
        assert_eq!(rows.len(), 1);
        assert_eq!(rows[0].description, "Confidentiel-test-020");
        let a = v.db.load(m, rows[0].id)?;
        assert_eq!(a.input.prenom, "Élodie");
        // Old snapshots retain both event details. Exports show the assumption just once.
        let note = b"promotion suppos";
        let count = |bytes: &[u8]| bytes.windows(note.len()).filter(|w| *w == note).count();
        let exported = exports::export_pdf(&a, &Ref::new()?)?;
        assert_eq!(count(&a.pdf), count(&exported) + 1);
        assert_eq!(v.db.load(m, rows[0].id)?.pdf, a.pdf);
        v.db.save(m, &a, None, false, "Essai 0.2.1")?;
        drop(v);
        assert_eq!(
            Vault::unlock(&root, password)?.db.revisions(m)?[0].numero,
            2
        );

        let backup = temp.path().join("original.clubak");
        fs::write(&backup, OLD)?;
        let target = temp.path().join("restored");
        let code = "LRU7-7ROJ-VYLJ-7BLX-7GQR-YIHZ-PCLD-B4DK";
        Vault::restore(&target, &backup, code, true, None)?;
        let v = Vault::recover(&target, code, "nouveau mot de passe fictif")?;
        assert_eq!(v.db.load(m, rows[0].id)?.fiche, a.fiche);
        assert_eq!(v.db.revisions(m)?.len(), 1);
        eprintln!(
            "SQLite {} — coffre et sauvegarde 0.2.0 vérifiés",
            rusqlite::version()
        );
        assert!(rusqlite::version_number() >= 3_054_000);
        Ok(())
    }

    #[test]
    fn passwords_recovery_and_encrypted_restore() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let root = temp.path().join("primary");
        let target = temp.path().join("new");
        let backup = temp.path().join("test.clubak");
        let old = temp.path().join("dossiers.sqlite3");
        fs::write(&old, b"original database")?;
        let password = "ma phrase de passe fictive";
        let new = "seconde phrase de passe";
        let code = recovery_code()?;
        let replacement = recovery_code()?;
        assert!(Vault::create(&root, "short", &code).is_err());
        let mut v = Vault::create(&root, password, &code)?;
        assert!(Vault::unlock(&root, password).is_err());
        let input = Input {
            nom: "Exemple-secret".into(),
            prenom: "Alice".into(),
            matricule: "0000000000001".into(),
            naissance: "1970-03-17".into(),
            nomination_provisoire: "1998-09-01".into(),
            groupe: "B1".into(),
            sous_groupe_id: "B1_ADMIN".into(),
            ..Input::default()
        };
        v.db.create_person(&input)?;
        let rf = Ref::new()?;
        let (input, d, result, fiche) = presentation::simulate(&input, &rf)?;
        let pdf = exports::pdf(&d, &result, &fiche, &rf)?;
        let a = Archive {
            input,
            result,
            fiche,
            pdf,
        };
        let m = &a.input.matricule;
        let id = v.db.save(m, &a, None, false, "révision fictive")?;
        let draft = v.seal_draft(b"test")?;
        assert_eq!(v.db.minutes()?, 15);
        v.db.set_minutes(5)?;
        v.backup(&backup)?;
        let path = v.database_path();
        for p in [&path, &backup, &root.join(ACCESS)] {
            let bytes = fs::read(p)?;
            for s in [
                "SQLite format 3",
                "Exemple-secret",
                password,
                code.as_str(),
                "%PDF-",
            ] {
                assert!(!bytes.windows(s.len()).any(|w| w == s.as_bytes()));
            }
        }
        let plain = rusqlite::Connection::open(&path)?;
        assert!(plain
            .query_row("SELECT count(*) FROM dossiers", [], |r| r.get::<_, i64>(0))
            .is_err());
        drop(plain);
        assert!(v.change_password("wrong", new).is_err());
        v.change_password(password, new)?;
        v.renew(new, &replacement)?;
        drop(v);
        assert!(Vault::unlock(&root, password).is_err());
        assert!(Vault::recover(&root, &code, password).is_err());
        let mut v = Vault::recover(&root, &replacement, password)?;
        assert_eq!(&**v.read_draft(&draft)?, b"test");
        assert_eq!(v.db.minutes()?, 5);
        v.db.delete_person(m)?;
        assert!(Vault::restore(&target, &backup, "wrong", false, None).is_err());
        assert!(!Vault::exists(&target));
        Vault::restore(&target, &backup, &code, true, None)?;
        let restored = Vault::unlock(&target, password)?;
        assert_eq!(restored.db.load(m, id)?.pdf, a.pdf);
        let broken = temp.path().join("bad.clubak");
        let mut data = fs::read(&backup)?;
        let i = data.len() - 50;
        data[i] ^= 1;
        fs::write(&broken, data)?;
        assert!(Vault::restore(&root, &broken, password, false, Some(&v)).is_err());
        assert!(v.db.search("", "", "")?.is_empty());
        let safety = Vault::restore(&root, &backup, password, false, Some(&v))?.unwrap();
        drop(v);
        assert_eq!(
            Vault::unlock(&root, password)?.db.load(m, id)?.fiche,
            a.fiche
        );
        let clean = temp.path().join("safety");
        Vault::restore(&clean, &safety, &replacement, true, None)?;
        assert!(Vault::unlock(&clean, password)?
            .db
            .search("", "", "")?
            .is_empty());
        assert_eq!(fs::read(&old)?, b"original database");
        Ok(())
    }
}
