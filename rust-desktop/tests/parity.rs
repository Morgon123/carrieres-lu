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
    let mut db = Db::memory().unwrap();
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
fn documents() {
    let rf = Ref::new().unwrap();
    let a = archive(&sample(), &rf);
    assert!(a.pdf.starts_with(b"%PDF-"));
    assert_eq!(exports::export_pdf(&a, &rf).unwrap(), a.pdf);
    let mut old = a.clone();
    old.pdf = b"%PDF-legacy".to_vec();
    assert_eq!(exports::export_pdf(&old, &rf).unwrap(), a.pdf);
    old.pdf = a.pdf.clone();
    old.pdf.extend_from_slice(b"/Author (Confidentiel)");
    assert_eq!(exports::export_pdf(&old, &rf).unwrap(), a.pdf);
    let links = &mut old.fiche.conditions_structure.as_mut().unwrap().rubriques;
    links
        .iter_mut()
        .flat_map(|r| &mut r.references)
        .next()
        .unwrap()
        .url = "https://legilux.public.lu/?Confidentiel".into();
    let pdf = exports::export_pdf(&old, &rf).unwrap();
    assert!(!String::from_utf8_lossy(&pdf).contains("Confidentiel"));
    old.fiche.conditions_structure = None;
    assert!(exports::export_pdf(&old, &rf).is_err());
    if let Ok(path) = std::env::var("CARRIERES_TEST_EXPORT") {
        std::fs::create_dir_all(&path).unwrap();
        std::fs::write(Path::new(&path).join("test.pdf"), a.pdf).unwrap();
    }
}
