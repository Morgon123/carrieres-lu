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
// Le moteur Python de référence reste figé. Q11 supprime uniquement la
// borne historique du supplément transport. Attentes établies à partir
// des dates saisies et de la cible 320, sans recalcul par le moteur Rust.
fn expected_fiche(case: &Case) -> (Fiche, bool) {
    let mut fiche = case.fiche.clone();
    let (old, new): (&[[&str; 6]], &[[&str; 6]]) = match case.name.as_str() {
        // Né le 01.01.1965, 55 ans avec effet au 01.02.2020; les 12 ans
        // depuis le 01.08.2007 sont acquis. 320 - 272 = 48; 320 - 284 = 36.
        "C2bis_TRANSPORT-1" => (
            &[
                ["", "7/13", "01-02-2022", "284", "", ""],
                [
                    "01-05-2022",
                    "7/13",
                    "",
                    "284",
                    "36",
                    "Conditions du supplément remplies",
                ],
            ],
            &[
                ["01-02-2020", "7/12", "", "272", "48", "55 ans"],
                ["", "7/13", "01-02-2022", "284", "36", ""],
            ],
        ),
        // Examen réussi le 17.06.2021, accès au grade 7 le 01.07.2021.
        // Les autres conditions sont déjà réunies; 320 - 284 = 36.
        "C2bis_TRANSPORT-9" => (
            &[[
                "01-05-2022",
                "7/13",
                "",
                "284",
                "36",
                "Conditions du supplément remplies",
            ]],
            &[[
                "01-07-2021",
                "7/13",
                "",
                "284",
                "36",
                "Conditions du supplément remplies",
            ]],
        ),
        _ => return (fiche, false),
    };
    let rows = |source: &[[&str; 6]]| -> Vec<Vec<String>> {
        source
            .iter()
            .map(|r| r.iter().map(|s| (*s).to_string()).collect())
            .collect()
    };
    let old = rows(old);
    let at = fiche
        .lignes
        .windows(old.len())
        .position(|r| r == old)
        .expect("La fiche Python figée ne correspond plus aux attentes Q11");
    assert_eq!(
        fiche
            .lignes
            .windows(old.len())
            .filter(|r| *r == old)
            .count(),
        1
    );
    fiche.lignes.splice(at..at + old.len(), rows(new));
    (fiche, true)
}

#[test]
fn python_parity() {
    let rf = Ref::new().unwrap();
    let cases = fixture();
    assert!(cases.len() >= 374);
    assert_eq!(
        cases
            .iter()
            .filter(|case| case.name.ends_with("-10"))
            .count(),
        rf.subgroups.len(),
        "Scénarios Q01 manquants"
    );
    let mut intentional_differences = 0;
    for case in &cases {
        let (_, _, r, f) =
            simulate(&case.input, &rf).unwrap_or_else(|e| panic!("{}: {e}", case.name));
        assert_eq!(r, case.result, "{}", case.name);
        let (expected, revised) = expected_fiche(case);
        assert_eq!(f, expected, "{}", case.name);
        intentional_differences += usize::from(revised);
    }
    assert_eq!(intentional_differences, 2);
    println!(
        "{} carrières identiques au Python 0.3 ; {} fiches identiques et {} fiches avec les seuls écarts Q11 attendus",
        cases.len(), cases.len() - intentional_differences, intentional_differences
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

#[test]
fn partial_name_search() {
    let mut db = Db::memory().unwrap();
    let mut v = sample();
    v.nom = "Wagner".into();
    db.create_person(&v).unwrap();
    assert_eq!(
        db.search("", "agner", "").unwrap()[0].person.matricule,
        v.matricule
    );
    assert_eq!(db.search("", " AgN ", "LOD").unwrap().len(), 1);
    assert!(db.search("", "%", "").unwrap().is_empty());
}

#[test]
fn applicable_dates() {
    let rf = Ref::new().unwrap();
    assert_eq!(rf.requirements(""), Requirements::default());
    for row in &rf.subgroups {
        let id = &row["sous_groupe_id"];
        let employee = id.starts_with("E_");
        let g = row["groupe"].as_str();
        let teaching = employee && id.ends_with("_ENSEIGNEMENT");
        assert_eq!(
            rf.requirements(id),
            Requirements {
                exam: matches!(g, "B1" | "C1" | "C2" | "C2bis") && !teaching,
                second_exam: id == "C2bis_TRANSPORT",
                training12: !employee || g == "B1",
                training30: true,
            },
            "{id}"
        );
    }
}

#[test]
fn legal_links_and_career_remarks() {
    use carrieres_lu_rust::{
        links::{checked_address, LegalLinks},
        presentation::career_lines,
    };
    let rf = Ref::new().unwrap();
    let a = archive(&sample(), &rf);
    let note = "Examen de promotion supposé réussi";
    let lines = career_lines(&a.fiche).collect::<Vec<_>>();
    let first = a
        .fiche
        .lignes
        .iter()
        .position(|l| l[5].contains(note))
        .unwrap();
    assert_eq!(lines[first], a.fiche.lignes[first]);
    assert_eq!(lines.iter().filter(|l| l[5].contains(note)).count(), 1);
    assert!(lines[first + 1..]
        .iter()
        .any(|row| row[5] == "Avancement en traitement"));
    let mut links = LegalLinks::catalogue().unwrap();
    for invalid in [
        "",
        "http://legilux.public.lu",
        "https://example.net",
        "https://user@legilux.public.lu",
        "https://legilux.public.lu:8443/path",
    ] {
        assert!(checked_address(invalid).is_err());
    }
    let old = a.fiche.conditions_structure.as_ref().unwrap().rubriques[0].references[0]
        .url
        .clone();
    let new = "https://legilux.public.lu/eli/etat/leg/rgd/2017/07/28/a678";
    links
        .sources
        .iter_mut()
        .find(|r| r.original == old)
        .unwrap()
        .current = new.into();
    let saved = LegalLinks::from_json(&links.to_json().unwrap()).unwrap();
    let bytes = exports::export_with_links(&a, &rf, &saved).unwrap();
    let text = String::from_utf8_lossy(&bytes);
    assert!(text.contains(new) && !text.contains(&old));
    assert_ne!(bytes, a.pdf);
    assert_eq!(exports::export_pdf(&a, &rf).unwrap(), a.pdf);
}
