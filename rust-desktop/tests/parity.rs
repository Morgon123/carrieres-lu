use carrieres_lu_rust::{
    database::{Archive, Db},
    engine::*,
    exports,
    presentation::{simulate, Fiche},
};
use serde::Deserialize;
use std::path::Path;
#[derive(Deserialize)]
struct Case {
    name: String,
    input: Input,
    result: Career,
    fiche: Fiche,
}
fn fixture() -> Vec<Case> {
    let path =
        std::env::var("CARRIERES_ORACLE").expect("Generate oracle.py and set CARRIERES_ORACLE");
    serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap()
}
#[test]
fn python_parity() {
    let rf = Ref::new().unwrap();
    let cases = fixture();
    assert!(cases.len() >= 330);
    for case in &cases {
        let (_, _, r, f) =
            simulate(&case.input, &rf).unwrap_or_else(|e| panic!("{}: {e}", case.name));
        assert_eq!(r, case.result, "{}", case.name);
        assert_eq!(f, case.fiche, "{}", case.name);
    }
    println!(
        "{} scénarios : résultat et fiche identiques au Python 0.3",
        cases.len()
    );
}
fn sample() -> Input {
    Input {
        matricule: "0000000000001".into(),
        nom: "Exemple".into(),
        prenom: "Élodie".into(),
        naissance: "1970-03-17".into(),
        nomination_provisoire: "1998-09-01".into(),
        groupe: "B1".into(),
        sous_groupe_id: "B1_ADMIN".into(),
        ..Input::default()
    }
}
fn archive(v: &Input, rf: &Ref) -> Archive {
    let (input, d, result, fiche) = simulate(v, rf).unwrap();
    let pdf = exports::pdf(&d, &result, &fiche, rf).unwrap();
    Archive {
        input,
        result,
        fiche,
        pdf,
    }
}
#[test]
fn revisions() {
    let mut db = Db::open(Path::new(":memory:")).unwrap();
    let rf = Ref::new().unwrap();
    let v = sample();
    let a = archive(&v, &rf);
    let m = &v.matricule;
    assert!(db.save(m, &a, None, false, "").is_err());
    db.create_person(&v).unwrap();
    assert!(db.create_person(&v).is_err());
    assert_eq!(db.search("", "exemple", "elodie").unwrap().len(), 1);
    assert_eq!(db.revisions(m).unwrap().len(), 0);
    let r1 = db.save(m, &a, None, false, "R1").unwrap();
    let r2 = db.save(m, &a, Some(r1), false, "R2").unwrap();
    let before = db.revisions(m).unwrap();
    assert_eq!(before[0].numero, 2);
    db.save(m, &a, Some(r2), true, "Écrasée").unwrap();
    let after = db.revisions(m).unwrap();
    assert_eq!(after[0].cree_utc, before[0].cree_utc);
    assert_eq!(after[0].numero, 2);
    assert_eq!(after[0].description, "Écrasée");
    db.rename(m, r2, "renommée").unwrap();
    assert_eq!(db.load(m, r2).unwrap().pdf, a.pdf);
    db.delete_revision(m, r1).unwrap();
    db.delete_revision(m, r2).unwrap();
    assert_eq!(db.search("", "", "").unwrap()[0].count, 0);
    let r3 = db.save(m, &a, None, false, "").unwrap();
    assert_eq!(db.revisions(m).unwrap()[0].numero, 3);
    let mut v2 = v.clone();
    v2.matricule = "0000000000002".into();
    db.create_person(&v2).unwrap();
    let a2 = archive(&v2, &rf);
    let second = db.save(&v2.matricule, &a2, None, false, "").unwrap();
    assert_eq!(db.revisions(&v2.matricule).unwrap()[0].numero, 1);
    assert!(db.load(m, second).is_err());
    db.delete_person(m).unwrap();
    assert!(db.load(m, r3).is_err());
    assert_eq!(db.search("", "", "").unwrap().len(), 1);
}
#[test]
fn validation() {
    let rf = Ref::new().unwrap();
    let v = sample();
    let mut bad = vec![];
    let mut x = v.clone();
    x.matricule = "123".into();
    bad.push(x);
    let mut x = v.clone();
    x.nomination_provisoire = "1998-09-02".into();
    bad.push(x);
    let mut x = v.clone();
    x.reduction = "13".into();
    bad.push(x);
    let mut x = v.clone();
    x.examen = "1999-01-01".into();
    bad.push(x);
    let mut x = v.clone();
    x.examen_2 = "2020-01-01".into();
    bad.push(x);
    let mut x = v.clone();
    x.formation_12 = "2024-01-01".into();
    x.formation_30 = "2023-01-01".into();
    bad.push(x);
    let mut x = v.clone();
    x.periodes = vec![
        PeriodInput {
            employeur: "A".into(),
            debut: "1990-01-01".into(),
            fin: "1996-01-01".into(),
        },
        PeriodInput {
            employeur: "B".into(),
            debut: "1995-01-01".into(),
            fin: "1997-01-01".into(),
        },
    ];
    bad.push(x);
    for x in bad {
        assert!(simulate(&x, &rf).is_err(), "{x:?}");
    }
    assert!(parse_date("29022000").is_ok());
    assert!(parse_date("29-02-1900").is_err());
}
#[test]
fn database_v1_migration() {
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("old.sqlite3");
    let v = sample();
    let rf = Ref::new().unwrap();
    let a = archive(&v, &rf);
    {
        let c = rusqlite::Connection::open(&path).unwrap();
        c.execute_batch(include_str!("../src/schema_v1.sql"))
            .unwrap();
        c.execute("INSERT INTO dossiers(matricule,nom,prenom,nom_recherche,prenom_recherche) VALUES (?,?,?,?,?)",rusqlite::params![v.matricule,v.nom,v.prenom,"exemple","elodie"]).unwrap();
        c.execute("INSERT INTO revisions(matricule,cree_utc,moteur,reference_statutaire,hash_catalogue,entrees,fiche,resultat,pdf,xlsx) VALUES (?,?,?,?,?,?,?,?,?,?)",rusqlite::params![v.matricule,"2026-01-01T00:00:00Z","python","2026-08-01","hash",serde_json::to_string(&a.input).unwrap(),serde_json::to_string(&a.fiche).unwrap(),serde_json::to_string(&a.result).unwrap(),a.pdf,b"PK-legacy".as_slice()]).unwrap();
    }
    let mut db = Db::open(&path).unwrap();
    let rev = db.revisions(&v.matricule).unwrap();
    assert_eq!(rev[0].numero, 1);
    assert_eq!(rev[0].cree_utc, rev[0].modifie_utc);
    assert_eq!(db.load(&v.matricule, rev[0].id).unwrap().fiche, a.fiche);
    let id = db.save(&v.matricule, &a, None, false, "").unwrap();
    let conn = rusqlite::Connection::open(&path).unwrap();
    let legacy_blob = |id| {
        conn.query_row("SELECT xlsx FROM revisions WHERE id=?", [id], |r| {
            r.get::<_, Vec<u8>>(0)
        })
        .unwrap()
    };
    assert_eq!(legacy_blob(rev[0].id), b"PK-legacy");
    assert!(legacy_blob(id).is_empty());
    db.save(&v.matricule, &a, Some(rev[0].id), true, "")
        .unwrap();
    assert!(legacy_blob(rev[0].id).is_empty());
    assert!(std::fs::read_dir(dir.path()).unwrap().any(|e| e
        .unwrap()
        .path()
        .extension()
        .is_some_and(|s| s == "bak")));
}
#[test]
fn documents() {
    let rf = Ref::new().unwrap();
    let a = archive(&sample(), &rf);
    assert!(a.pdf.starts_with(b"%PDF-"));
    assert_eq!(exports::export_pdf(&a, &rf).as_ref(), a.pdf);
    let mut old = a.clone();
    old.pdf = b"%PDF-legacy".to_vec();
    assert_eq!(exports::export_pdf(&old, &rf).as_ref(), a.pdf);
    old.fiche.conditions_structure = None;
    assert_eq!(exports::export_pdf(&old, &rf).as_ref(), b"%PDF-legacy");
    if let Ok(path) = std::env::var("CARRIERES_TEST_EXPORT") {
        std::fs::create_dir_all(&path).unwrap();
        std::fs::write(Path::new(&path).join("test.pdf"), a.pdf).unwrap();
    }
}
