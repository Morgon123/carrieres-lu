//! Reproducible reliability checks. Only throwaway fixtures are opened.
use super::*;
use crate::{
    engine::Ref,
    exports, presentation,
    vault::{recovery_code, Vault},
};
use std::{fs, time::Instant};

const PW: &str = "essai local fictif 023";
const FIRST: &str = "0000000000001";

fn sample() -> Result<Archive> {
    let v = Input {
        nom: "Exemple".into(),
        prenom: "Élodie".into(),
        matricule: FIRST.into(),
        naissance: "1970-03-17".into(),
        nomination_provisoire: "1998-09-01".into(),
        groupe: "B1".into(),
        sous_groupe_id: "B1_ADMIN".into(),
        ..Input::default()
    };
    let rf = Ref::new()?;
    let (input, d, result, fiche) = presentation::simulate(&v, &rf)?;
    let pdf = exports::pdf(&d, &result, &fiche, &rf)?;
    Ok(Archive {
        input,
        result,
        fiche,
        pdf,
    })
}

#[test]
fn all_matching_people_are_reachable() -> Result<()> {
    let mut db = Db::memory()?;
    let mut input = sample()?.input;
    for i in 1..=502 {
        input.matricule = format!("{i:013}");
        db.create_person(&input)?;
    }
    let people = db.search("", "xemp", "LODI")?;
    assert_eq!(people.len(), 502);
    assert_eq!(people[501].person.matricule, "0000000000502");
    assert_eq!(db.search("502", "", "")?.len(), 1);
    Ok(())
}

#[test]
fn missing_access_file_is_not_a_new_installation() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let dir = tmp.path();
    let code = recovery_code()?;
    let mut v = Vault::create(dir, PW, &code)?;
    v.db.create_person(&sample()?.input)?;
    let path = v.database_path();
    drop(v);
    let bytes = fs::read(&path)?;
    fs::rename(dir.join("acces.json"), dir.join("access-test"))?;
    assert!(Vault::unlock(dir, PW).is_err());
    assert!(
        Vault::create(dir, PW, &code).is_err(),
        "orphaned database allowed a new vault"
    );
    assert!(!dir.join("acces.json").exists());
    assert_eq!(bytes, fs::read(&path)?);
    fs::rename(dir.join("access-test"), dir.join("acces.json"))?;
    assert_eq!(Vault::unlock(dir, PW)?.db.person(FIRST)?.nom, "Exemple");
    Ok(())
}

// These hooks are compiled only into the library test binary. Exit the child
// without dropping connections or running Rust cleanup at the commit boundary.
thread_local! { static STOP: std::cell::Cell<&'static str> = const { std::cell::Cell::new("") }; }
pub(crate) fn interrupt(point: &str, connection: Option<&Connection>) -> Result<()> {
    if STOP.with(|armed| armed.get() == point) {
        if let Some(conn) = connection {
            conn.cache_flush()?;
        }
        std::process::exit(86);
    }
    Ok(())
}

#[test]
fn interrupted_writes() -> Result<()> {
    const CHILD: &str = "CARRIERES_TEST_WRITE_INTERRUPTION";
    if let Ok(mode) = std::env::var(CHILD) {
        let path = Path::new("temporary-audit-vault");
        let mut v = Vault::unlock(path, PW)?;
        if mode == "restore" {
            STOP.with(|s| s.set("restore"));
            Vault::restore(path, Path::new("old.clubak"), PW, false, Some(&v))?;
        } else {
            let previous = v.db.revisions(FIRST)?[0].id;
            STOP.with(|s| s.set("save"));
            v.db.save(
                FIRST,
                &sample()?,
                Some(previous),
                mode == "replace",
                "Uncommitted",
            )?;
        }
        bail!("Test interruption was not reached");
    }

    let tmp = tempfile::tempdir()?;
    let dir = tmp.path().join("temporary-audit-vault");
    let mut v = Vault::create(&dir, PW, &recovery_code()?)?;
    let a = sample()?;
    v.db.create_person(&a.input)?;
    v.backup(&tmp.path().join("old.clubak"))?;
    let id = v.db.save(FIRST, &a, None, false, "Original")?;
    let header = fs::read(dir.join("acces.json"))?;
    drop(v);
    for mode in ["insert", "replace", "restore"] {
        let status = std::process::Command::new(std::env::current_exe()?)
            .current_dir(tmp.path())
            .env(CHILD, mode)
            .args([
                "--exact",
                "database::audit::interrupted_writes",
                "--nocapture",
            ])
            .status()?;
        assert_eq!(status.code(), Some(86), "{mode}");
        assert_eq!(fs::read(dir.join("acces.json"))?, header);
        let reopened = Vault::unlock(&dir, PW)?;
        reopened.db.verify()?;
        let rows = reopened.db.revisions(FIRST)?;
        assert_eq!(rows.len(), 1);
        assert_eq!(rows[0].description, "Original");
        assert_eq!(reopened.db.load(FIRST, id)?.pdf, a.pdf);
    }
    let mut reopened = Vault::unlock(&dir, PW)?;
    reopened
        .db
        .save(FIRST, &a, Some(id), false, "After recovery")?;
    assert_eq!(reopened.db.revisions(FIRST)?[0].numero, 2);
    Ok(())
}

#[test]
fn failed_writes_preserve_revisions() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let mut v = Vault::create(tmp.path(), PW, &recovery_code()?)?;
    let a = sample()?;
    v.db.create_person(&a.input)?;
    let id = v.db.save(FIRST, &a, None, false, "Original")?;
    // Exhaust SQLite's allowed page count without filling the host disk.
    let pages: i64 = v.db.conn.query_row("PRAGMA page_count", [], |r| r.get(0))?;
    v.db.conn
        .execute_batch(&format!("PRAGMA max_page_count={pages}"))?;
    let mut larger = a.clone();
    larger.pdf.resize(2_000_000, 0);
    for overwrite in [true, false] {
        let e =
            v.db.save(FIRST, &larger, Some(id), overwrite, "No space")
                .unwrap_err();
        assert_eq!(
            e.downcast_ref::<rusqlite::Error>()
                .unwrap()
                .sqlite_error_code(),
            Some(rusqlite::ErrorCode::DiskFull)
        );
    }
    v.db.conn.execute_batch("PRAGMA query_only=ON")?;
    assert!(v.db.delete_revision(FIRST, id).is_err());
    assert!(v.db.rename(FIRST, id, "Read only").is_err());
    drop(v);
    let mut v = Vault::unlock(tmp.path(), PW)?;
    v.db.verify()?;
    assert_eq!(v.db.load(FIRST, id)?.pdf, a.pdf);
    assert_eq!(v.db.revisions(FIRST)?[0].description, "Original");
    v.db.save(FIRST, &a, Some(id), false, "Accepted")?;
    assert_eq!(v.db.revisions(FIRST)?[0].numero, 2);
    Ok(())
}

#[test]
fn damaged_or_missing_files() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let dir = tmp.path().join("coffre");
    let a = sample()?;
    let mut v = Vault::create(&dir, PW, &recovery_code()?)?;
    v.db.create_person(&a.input)?;
    let id = v.db.save(FIRST, &a, None, false, "Original")?;
    let path = v.database_path();
    let backup = tmp.path().join("test.clubak");
    v.backup(&backup)?;
    let b = fs::read(&backup)?;
    for size in [0, 9, 20, b.len() - 1] {
        fs::write(&backup, &b[..size])?;
        assert!(Vault::restore(&dir, &backup, PW, false, Some(&v)).is_err());
        assert_eq!(v.db.load(FIRST, id)?.pdf, a.pdf);
    }
    assert!(v.backup(&tmp.path().join("absent/test.clubak")).is_err());
    drop(v);
    let data = fs::read(&path)?;
    fs::remove_file(&path)?;
    assert!(Vault::unlock(&dir, PW).is_err());
    assert!(!path.exists());
    fs::write(&path, &data[..128])?;
    assert!(Vault::unlock(&dir, PW).is_err());
    assert_eq!(fs::read(&path)?, &data[..128]);
    fs::write(&path, &data)?;
    let v = Vault::unlock(&dir, PW)?;
    assert_eq!(v.db.load(FIRST, id)?.pdf, a.pdf);
    for _ in 0..50 {
        let revision = v.db.revisions(FIRST)?;
        assert_eq!(revision.len(), 1);
        assert_eq!(v.db.load(FIRST, id)?.fiche, a.fiche);
    }
    Ok(())
}

// Bulk seeding is outside the timings. Real B1 snapshots include the entire
// generated PDF. Each person has five revisions and a unique matricule.
fn populate(db: &mut Db, start: usize, end: usize) -> Result<()> {
    let a = sample()?;
    let rf = Ref::new()?;
    let mut samples = vec![];
    for i in 0..20 {
        let mut v = a.input.clone();
        v.nom = format!("Exemple {i:02}");
        let (input, d, result, fiche) = presentation::simulate(&v, &rf)?;
        let pdf = exports::pdf(&d, &result, &fiche, &rf)?;
        samples.push((input, json(&fiche)?, json(&result)?, pdf));
    }
    let h = catalogue_hash();
    let now = timestamp();
    for first in (start..end).step_by(100) {
        let tx = db.conn.transaction()?;
        {
            let mut add_person=tx.prepare("INSERT INTO dossiers(matricule,nom,prenom,nom_recherche,prenom_recherche,naissance,prochain_numero) VALUES (?,?,?,?,?,?,6)")?;
            let mut add_revision=tx.prepare("INSERT INTO revisions(matricule,numero,description,cree_utc,modifie_utc,moteur,reference_statutaire,hash_catalogue,entrees,fiche,resultat,pdf) VALUES (?,?,'Essai',?,?,'rust-slint-0.2','2026-08-01',?,?,?,?,?)")?;
            for i in first..end.min(first + 100) {
                let (input, f, r, pdf) = &mut samples[i % 20];
                input.matricule = format!("{:013}", i + 1);
                add_person.execute(params![
                    input.matricule,
                    input.nom,
                    input.prenom,
                    normalize(&input.nom),
                    normalize(&input.prenom),
                    input.naissance
                ])?;
                let data = json(input)?;
                for n in 1..=5 {
                    add_revision.execute(params![
                        input.matricule,
                        n,
                        now,
                        now,
                        h,
                        data,
                        *f,
                        *r,
                        *pdf
                    ])?;
                }
            }
        }
        tx.commit()?;
    }
    Ok(())
}

fn timed<T>(f: impl FnOnce() -> Result<T>) -> Result<(T, f64)> {
    let begin = Instant::now();
    let result = f()?;
    Ok((result, begin.elapsed().as_secs_f64() * 1000.))
}

fn median(mut op: impl FnMut() -> Result<()>) -> Result<f64> {
    let mut ms = Vec::new();
    for _ in 0..9 {
        ms.push(timed(&mut op)?.1);
    }
    ms.sort_by(f64::total_cmp);
    Ok(ms[4])
}

#[cfg(windows)]
fn peak_mib() -> String {
    // Read the working set of the current test process only.
    std::process::Command::new("powershell.exe")
        .args([
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            &format!(
                "[math]::Round((Get-Process -Id {}).PeakWorkingSet64 / 1MB)",
                std::process::id()
            ),
        ])
        .output()
        .ok()
        .filter(|o| o.status.success())
        .map(|o| String::from_utf8_lossy(&o.stdout).trim().to_owned())
        .unwrap_or_else(|| "n/a".into())
}
#[cfg(not(windows))]
fn peak_mib() -> String {
    fs::read_to_string("/proc/self/status")
        .unwrap_or_default()
        .lines()
        .find(|line| line.starts_with("VmHWM:"))
        .and_then(|line| line.split_whitespace().nth(1)?.parse::<u64>().ok())
        .map(|kb| (kb / 1024).to_string())
        .unwrap_or_else(|| "n/a".into())
}

#[test]
#[ignore = "Encrypted volume test, up to 50,000 revisions in a temporary directory"]
fn volume() -> Result<()> {
    let max = std::env::var("CARRIERES_AUDIT_MAX")
        .unwrap_or_else(|_| "10000".into())
        .parse::<usize>()?;
    ensure!([100, 500, 2000, 10000].contains(&max), "Unknown test size");
    let tmp = tempfile::tempdir()?;
    let dir = tmp.path().join("db");
    let backup = tmp.path().join("test.clubak");
    let mut v = Vault::create(&dir, PW, &recovery_code()?)?;
    let mut previous = 0;
    let rf = Ref::new()?;
    for n in [100, 500, 2000, 10000].into_iter().filter(|n| *n <= max) {
        populate(&mut v.db, previous, n)?;
        previous = n;
        let size = fs::metadata(v.database_path())?.len() / 1_048_576;
        drop(v);
        let (unlocked, unlock) = timed(|| Vault::unlock(&dir, PW))?;
        v = unlocked;
        let m = format!("{n:013}");
        let all = median(|| {
            let list = v.db.search("", "", "")?;
            assert_eq!(list.len(), n);
            assert!(list.iter().all(|row| row.count == 5));
            Ok(())
        })?;
        let partial = median(|| {
            assert_eq!(v.db.search("", "mple 19", "lod")?.len(), n / 20);
            Ok(())
        })?;
        let open = median(|| {
            v.db.person(&m)?;
            let rev = v.db.revisions(&m)?;
            assert_eq!(rev[0].numero, 5);
            v.db.load(&m, rev[0].id)?;
            Ok(())
        })?;
        let revisions = v.db.revisions(&m)?;
        let mut index = 0;
        let switch = median(|| {
            index = (index + 1) % 5;
            v.db.load(&m, revisions[index].id)?;
            Ok(())
        })?;
        let a = v.db.load(&m, revisions[0].id)?;
        let pdf = median(|| {
            assert_eq!(exports::export_pdf(&a, &rf)?, a.pdf);
            Ok(())
        })?;
        let (id, save) = timed(|| v.db.save(&m, &a, None, false, "New"))?;
        let (_, replace) = timed(|| v.db.save(&m, &a, Some(id), true, "Replace"))?;
        let (_, delete) = timed(|| v.db.delete_revision(&m, id))?;
        let (_, copy) = timed(|| v.backup(&backup))?;
        let restore_dir = tmp.path().join("restored");
        let (_, restore) = timed(|| Vault::restore(&restore_dir, &backup, PW, false, None))?;
        let restored = Vault::unlock(&restore_dir, PW)?;
        let people = restored.db.search("", "", "")?;
        assert_eq!(people.len(), n);
        assert!(people.iter().all(|r| r.count == 5));
        assert_eq!(restored.db.load(&m, revisions[0].id)?.pdf, a.pdf);
        drop(restored);
        println!("AUDIT people={n} revisions={} MiB={size} peak_MiB={} ms unlock={unlock:.2} all={all:.2} partial={partial:.2} open={open:.2} switch={switch:.2} pdf={pdf:.2} save={save:.2} overwrite={replace:.2} delete={delete:.2} backup={copy:.2} restore={restore:.2}", n*5,peak_mib());
        fs::remove_dir_all(&restore_dir)?;
        fs::remove_file(&backup)?;
    }
    Ok(())
}
