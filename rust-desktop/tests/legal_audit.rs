// Tests d'attentes indépendantes. Les résultats attendus ne sont jamais
// produits par le moteur Python ou le moteur Rust.
#[path = "legal/grilles.rs"]
mod grilles;
use carrieres_lu_rust::engine::{self, Career, Event, Input, PeriodInput, Ref};
use chrono::NaiveDate;

fn date(s: &str) -> NaiveDate {
    NaiveDate::parse_from_str(s, "%Y-%m-%d").unwrap()
}
fn input(career: &str, subgroup: &str) -> Input {
    let employee = career.starts_with("E_");
    Input {
        statut: if employee { "EMPLOYE" } else { "FONCTIONNAIRE" }.into(),
        matricule: "0000000000001".into(),
        nom: "Fictif".into(),
        prenom: "Exemple".into(),
        naissance: "1980-02-29".into(),
        nomination_provisoire: "2026-09-01".into(),
        groupe: career
            .trim_start_matches("E_")
            .split('_')
            .next()
            .unwrap()
            .into(),
        sous_groupe_id: subgroup.into(),
        ..Input::default()
    }
}
fn calculate(rf: &Ref, v: &Input) -> Career {
    let (_, d) = engine::validate(v, rf).unwrap_or_else(|e| panic!("{} : {e}", v.sous_groupe_id));
    engine::calculate(&d, rf).unwrap()
}
fn period(a: &str, b: &str) -> PeriodInput {
    PeriodInput {
        employeur: "Employeur fictif".into(),
        debut: a.into(),
        fin: b.into(),
    }
}
fn event(e: &Event, when: &str, nature: &str, grade: &str, echelon: usize, points: i32) {
    assert_eq!(e.date, date(when));
    assert_eq!(e.nature, nature);
    assert_eq!(
        (&*e.situation.grade, e.situation.echelon, e.situation.points),
        (grade, echelon, points)
    );
}

#[test]
fn legal_grids_and_supported_structures() {
    let rf = Ref::new().unwrap();
    let mut grid_count = 0;
    let mut point_count = 0;
    let mut subgroup_count = 0;
    for &(career, grades, subgroups) in grilles::CAREERS {
        assert_eq!(rf.grades(career).unwrap(), grades, "{career}");
        grid_count += grades.len();
        for grade in grades {
            let expected = grilles::expected(career, grade, false);
            assert_eq!(rf.grid(career, grade), &expected, "{career}/{grade}");
            point_count += expected.len();
        }
        for subgroup in subgroups {
            subgroup_count += 1;
            assert_eq!(rf.subgroup(subgroup).unwrap()["carriere_id"], career);
            if subgroup.ends_with("_ENSEIGNEMENT") {
                for grade in grades {
                    assert_eq!(
                        rf.grid(career, grade),
                        &grilles::expected(career, grade, true),
                        "{subgroup}/{grade}"
                    );
                }
            }
        }
    }
    assert_eq!(rf.grids.len(), grid_count);
    assert_eq!(rf.subgroups.len(), subgroup_count);
    assert_eq!(rf.careers.len(), grilles::CAREERS.len());
    println!("{subgroup_count} sous-groupes, {grid_count} grilles, {point_count} valeurs indiciaires comparés aux transcriptions des textes.");
}

#[test]
fn entry_dates_and_ordinary_initiation_for_all_subgroups() {
    let rf = Ref::new().unwrap();
    // Dates établies manuellement à partir d'une entrée le 01.09.2026.
    // Date, durée effective, échelon à la ligne du début, échelon acquis ce jour.
    // Le quatrième échelon est acquis à 12 mois computables; le cinquième à 36.
    let cases = [
        (24, 0, "2028-09-01", 24, 4, 4),
        (24, 1, "2028-08-01", 23, 4, 4),
        (24, 6, "2028-03-01", 18, 4, 4),
        (24, 11, "2027-10-01", 13, 4, 4),
        (24, 12, "2027-09-01", 12, 3, 4),
        (36, 0, "2029-09-01", 36, 4, 5),
        (36, 1, "2029-08-01", 35, 4, 4),
        (36, 12, "2028-09-01", 24, 4, 4),
    ];
    let mut count = 0;
    for &(career, grades, subgroups) in grilles::CAREERS {
        let employee = career.starts_with("E_");
        let g = grades[0];
        let p = grilles::expected(career, g, false);
        for subgroup in subgroups {
            for &(normal, reduction, definitive, months, initial, acquired) in &cases {
                if employee && normal == 36 {
                    continue;
                }
                let mut v = input(career, subgroup);
                v.duree_service = normal.to_string();
                v.reduction = reduction.to_string();
                let result = calculate(&rf, &v);
                assert_eq!(result.nomination_definitive, date(definitive), "{subgroup}");
                assert_eq!(result.bonification_mois, months);
                assert_eq!(result.debut_fictif, date("2026-09-01"));
                assert_eq!(result.periodes.len(), 1);
                let auto = &result.periodes[0];
                assert!(auto.automatique);
                assert_eq!(
                    (auto.debut_retenu, auto.fin_retenue, auto.mois),
                    (date("2026-09-01"), date(definitive), months)
                );
                assert_eq!(
                    auto.periode.employeur,
                    if employee {
                        "Période d’initiation"
                    } else {
                        "Service provisoire"
                    }
                );
                event(
                    &result.computation[0],
                    "2026-09-01",
                    "DEBUT_FICTIF",
                    g,
                    3,
                    p[2],
                );
                let first = if employee { 3 } else { 4 };
                event(
                    &result.carriere[0],
                    "2026-09-01",
                    "NOMINATION_PROVISOIRE",
                    g,
                    first,
                    p[first - 1],
                );
                let second_year = employee && months > 12;
                if second_year {
                    event(
                        &result.carriere[1],
                        "2027-09-01",
                        "INITIATION_DEUXIEME_ANNEE",
                        g,
                        4,
                        p[3],
                    );
                }
                let i = 1 + usize::from(second_year);
                event(
                    &result.carriere[i],
                    definitive,
                    "NOMINATION_DEFINITIVE",
                    g,
                    initial,
                    p[initial - 1],
                );
                if initial != acquired {
                    event(
                        &result.carriere[i + 1],
                        definitive,
                        "AVANCEMENT_ECHELON",
                        g,
                        acquired,
                        p[acquired - 1],
                    );
                } else {
                    assert!(result
                        .carriere
                        .get(i + 1)
                        .is_none_or(|e| e.date > date(definitive)));
                }
                count += 1;
            }
        }
    }
    println!("{count} situations de début de carrière contrôlées.");
}

#[test]
fn bonification_month_boundaries_and_continuity() {
    let rf = Ref::new().unwrap();
    // B1 : grade 7, points transcrits (194,203,212,221,230...).
    // Périodes établies manuellement : dates avant/après report et nombre de mois.
    let mut v = input("B1", "B1_ADMIN");
    v.nomination_provisoire = "2025-01-01".into();
    v.periodes = vec![
        period("2021-02-01", "2022-06-12"), // 17 mois
        period("2018-03-15", "2020-08-20"), // 29 mois
        period("2024-12-05", "2024-12-31"), // 0 mois
    ];
    let r = calculate(&rf, &v);
    assert_eq!(r.nomination_definitive, date("2027-01-01"));
    assert_eq!(r.bonification_mois, 70);
    assert_eq!(r.debut_fictif, date("2021-03-01"));
    let expected = [
        ("2018-04-01", "2020-09-01", 29, false),
        ("2021-02-01", "2022-07-01", 17, false),
        ("2025-01-01", "2025-01-01", 0, false),
        ("2025-01-01", "2027-01-01", 24, true),
    ];
    assert_eq!(r.periodes.len(), expected.len());
    for (p, (a, b, m, auto)) in r.periodes.iter().zip(expected) {
        assert_eq!(
            (p.debut_retenu, p.fin_retenue, p.mois, p.automatique),
            (date(a), date(b), m, auto)
        );
    }
    let states = [
        ("2021-03-01", "DEBUT_FICTIF", 3, 194),
        ("2022-03-01", "ECHELON_FICTIF", 4, 203),
        ("2024-03-01", "ECHELON_FICTIF", 5, 212),
        ("2026-03-01", "ECHELON_FICTIF", 6, 221),
    ];
    assert_eq!(r.computation.len(), states.len());
    for (e, (d, n, i, p)) in r.computation.iter().zip(states) {
        event(e, d, n, "7", i, p);
    }
    event(
        &r.carriere[1],
        "2027-01-01",
        "NOMINATION_DEFINITIVE",
        "7",
        6,
        221,
    );
    event(
        &r.carriere[2],
        "2028-03-01",
        "AVANCEMENT_ECHELON",
        "7",
        7,
        230,
    );
    // La réduction raccourcit le service réel mais ne retranche pas deux fois
    // les mois : la date fictive avant le service reste identique.
    v.reduction = "6".into();
    let reduced = calculate(&rf, &v);
    assert_eq!(reduced.nomination_definitive, date("2026-07-01"));
    assert_eq!(reduced.bonification_mois, 64);
    assert_eq!(reduced.debut_fictif, date("2021-03-01"));

    // Même règle d'ancienneté pour l'employé ordinaire et le personnel enseignant.
    for (c, sg) in [
        ("E_B1", "E_B1_ADMIN"),
        ("A1", "A1_ENSEIGNEMENT"),
        ("E_B1", "E_B1_ENSEIGNEMENT"),
    ] {
        let mut other = input(c, sg);
        other.nomination_provisoire = v.nomination_provisoire.clone();
        other.periodes = v.periodes.clone();
        let other = calculate(&rf, &other);
        assert_eq!(other.bonification_mois, 70);
        assert_eq!(other.debut_fictif, date("2021-03-01"));
    }

    // Année bissextile, passage d'année et limites originales avant report.
    v.periodes = vec![
        period("2024-02-29", "2024-03-01"),
        period("2023-12-31", "2024-02-01"),
    ];
    v.reduction = "0".into();
    let r = calculate(&rf, &v);
    assert_eq!(r.bonification_mois, 25);
    assert_eq!(r.debut_fictif, date("2024-12-01"));
    assert_eq!(r.periodes[1].mois, 0);
    // Deux expériences successives, avec une date commune : convention
    // semi-ouverte documentée, aucune double comptabilisation du mois.
    v.periodes = vec![
        period("2024-01-01", "2024-06-15"),
        period("2024-06-15", "2024-12-01"),
    ];
    let adjacent = calculate(&rf, &v);
    assert_eq!(adjacent.bonification_mois, 35);
    assert_eq!(adjacent.debut_fictif, date("2024-02-01"));
}

#[test]
fn invalid_entry_reduction_and_periods_are_rejected() {
    let rf = Ref::new().unwrap();
    let base = input("B1", "B1_ADMIN");
    for duration in ["12", "23", "25", "37"] {
        let mut v = base.clone();
        v.duree_service = duration.into();
        assert!(engine::validate(&v, &rf).is_err(), "durée {duration}");
    }
    for reduction in ["-1", "13", "1.5", "12.0"] {
        let mut v = base.clone();
        v.reduction = reduction.into();
        assert!(engine::validate(&v, &rf).is_err(), "réduction {reduction}");
    }
    let mut employee = input("E_B1", "E_B1_ADMIN");
    employee.duree_service = "36".into();
    assert!(engine::validate(&employee, &rf).is_err());
    let mut v = base.clone();
    v.nomination_provisoire = "2026-09-02".into();
    assert!(engine::validate(&v, &rf).is_err());
    for (a, b) in [
        ("1980-02-29", "2020-01-01"),
        ("2025-02-01", "2025-01-01"),
        ("2026-08-01", "2026-09-02"),
        ("2025-01-01", ""),
        ("2025-02-29", "2025-03-01"),
    ] {
        let mut v = base.clone();
        v.periodes = vec![period(a, b)];
        assert!(engine::validate(&v, &rf).is_err(), "{a} {b}");
    }
    // Chevauchement réel, même si le report donne des périodes jointives.
    let mut v = base.clone();
    v.periodes = vec![
        period("2025-01-01", "2025-06-16"),
        period("2025-06-15", "2025-12-01"),
    ];
    assert!(engine::validate(&v, &rf).is_err());
}

#[test]
fn bonification_end_on_entry_date() {
    // Q01 : décision métier du 23.12.2026. Fin exclusive pour le
    // décompte, borne inclusive pour la saisie.
    let rf = Ref::new().unwrap();
    for &(career, _, subgroups) in grilles::CAREERS {
        for subgroup in subgroups {
            let mut v = input(career, subgroup);
            v.periodes = vec![period("2026-07-01", "2026-08-31")];
            let before = calculate(&rf, &v);
            v.periodes[0].fin = "2026-09-01".into();
            let equal = calculate(&rf, &v);
            assert_eq!(equal.bonification_mois, 26, "{subgroup}");
            assert_eq!(equal.debut_fictif, date("2026-07-01"), "{subgroup}");
            assert_eq!(before.computation, equal.computation, "{subgroup}");
            assert_eq!(before.carriere, equal.carriere, "{subgroup}");
            assert_eq!(before.bonification_mois, equal.bonification_mois);
            assert_eq!(before.debut_fictif, equal.debut_fictif);
            let manual = equal.periodes.iter().find(|p| !p.automatique).unwrap();
            assert_eq!(manual.fin_retenue, date("2026-09-01"));
            assert_eq!(manual.mois, 2);
            v.periodes[0].fin = "2026-09-02".into();
            assert!(engine::validate(&v, &rf).is_err(), "{subgroup}");
            v.periodes = vec![period("2026-09-01", "2026-09-01")];
            assert!(engine::validate(&v, &rf).is_err(), "{subgroup}");
        }
    }
}

#[test]
fn legal_inventory_covers_reference_catalogue() {
    use std::collections::BTreeMap;
    let mut references = BTreeMap::<String, usize>::new();
    let mut reader = csv::ReaderBuilder::new()
        .delimiter(b';')
        .from_reader(include_str!("../../data/regles_references.csv").as_bytes());
    for row in reader.records() {
        let row = row.unwrap();
        *references.entry(row[0].to_owned()).or_default() += 1;
    }
    let mut inventory = csv::ReaderBuilder::new()
        .delimiter(b';')
        .from_reader(include_str!("../../docs/audit-0.2.4/inventaire.csv").as_bytes());
    for row in inventory.records() {
        let row = row.unwrap();
        assert_eq!(
            references.remove(&row[0]),
            Some(row[2].parse().unwrap()),
            "inventaire à actualiser : {}",
            &row[0]
        );
        assert!((1..=10).contains(&row[1].parse::<usize>().unwrap()));
        assert!(matches!(
            &row[4],
            "TESTE" | "TESTE_PARTIEL" | "A_FAIRE" | "A_CLARIFIER" | "HORS_PERIMETRE"
        ));
    }
    assert!(
        references.is_empty(),
        "règles non inventoriées : {references:?}"
    );
}
