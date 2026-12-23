// Tests d'attentes indépendantes. Les résultats attendus ne sont jamais
// produits par le moteur Python ou le moteur Rust.
#[path = "legal/combinaisons.rs"]
mod combinaisons;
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

// Seuils transcrits des art. 12 F, 43-47 E et 37/95 M, sous réserve
// des conditions présumées remplies et des délais du projet.
// Les années sont comptées depuis le début de carrière, non le départ fictif.
#[test]
fn ordinary_grade_progression_all_subgroups() {
    let rf = Ref::new().unwrap();
    let mut count = 0;
    for &(career, grades, subgroups) in grilles::CAREERS {
        let (years, general): (&[i32], usize) = match career {
            "A1" | "A2" => (&[3, 6, 12, 20], 2),
            "B1" | "C2bis_TRANSPORT" => (&[3, 6, 9, 12, 15, 20], 3),
            "C1" | "C2" | "C2bis_MUNICIPAL" => (&[3, 6, 12, 20], 2),
            "E_A1" | "E_A2" => (&[4, 7, 20], 2),
            "E_B1" => (&[4, 7, 11, 19, 25], 3),
            "E_C1" => (&[4, 7, 19], 2),
            "E_C2" => (&[3, 6, 19], 2),
            _ => panic!("Carrière non auditée : {career}"),
        };
        for subgroup in subgroups {
            let music = subgroup.ends_with("_ENSEIGNEMENT");
            let mut v = input(career, subgroup);
            if career == "C2bis_TRANSPORT" {
                v.examen_2 = "2029-10-01".into();
            }
            let r = calculate(&rf, &v);
            let changes: Vec<_> = r
                .carriere
                .iter()
                .filter(|e| matches!(e.nature.as_str(), "AVANCEMENT_GRADE" | "PROMOTION"))
                .collect();
            assert_eq!(changes.len(), years.len(), "{subgroup}");
            for (i, ((e, y), grade)) in changes.iter().zip(years).zip(&grades[1..]).enumerate() {
                let expected = date(&format!("{}-09-01", 2028 + y));
                assert_eq!(e.date, expected, "{subgroup}/{grade}");
                assert_eq!(e.situation.grade, *grade);
                assert_eq!(
                    e.nature,
                    if music || i < general {
                        "AVANCEMENT_GRADE"
                    } else {
                        "PROMOTION"
                    }
                );
            }
            let end = &r.carriere.last().unwrap().situation;
            let grid = grilles::expected(career, grades.last().unwrap(), music);
            assert_eq!(
                (end.grade.as_str(), end.echelon, end.points),
                (*grades.last().unwrap(), grid.len(), *grid.last().unwrap())
            );
            assert_eq!(r.motif_fin, "PLAFOND_CARRIERE");
            count += 1;
        }
    }
    assert_eq!(count, 34);
    println!("{count} parcours ordinaires complets contrôlés.");
}

// Le classement est comparé aux grilles transcrites indépendamment du CSV.
// Comprend les derniers échelons et allongements, même rarement atteints.
#[test]
fn grade_classification_all_origin_steps() {
    let rf = Ref::new().unwrap();
    let mut count = 0;
    for &(career, grades, _) in grilles::CAREERS {
        for pair in grades.windows(2) {
            let (origin, destination) = (pair[0], pair[1]);
            let from = grilles::expected(career, origin, false);
            let to = grilles::expected(career, destination, false);
            for (n, points) in from.iter().enumerate() {
                let maximum = n + 1 == from.len();
                let threshold = if maximum { *points } else { from[n + 1] };
                let expected_points = to
                    .iter()
                    .copied()
                    .filter(|p| *p > threshold)
                    .min()
                    .unwrap_or_else(|| panic!("{career} {origin}/{n}: aucun échelon supérieur"));
                let first = to.iter().position(|p| *p == expected_points).unwrap();
                let expected = if maximum {
                    (first + 1).min(to.len() - 1)
                } else {
                    first
                };
                let initial = engine::Situation {
                    grade: origin.into(),
                    echelon: n + 1,
                    points: *points,
                };
                let res = rf.change(career, &initial, destination).unwrap();
                assert_eq!(
                    (res.grade.as_str(), res.echelon, res.points),
                    (destination, expected + 1, to[expected]),
                    "{career} {origin}/{}",
                    n + 1
                );
                count += 1;
            }
        }
    }
    println!("{count} classements de grade sur attentes indépendantes.");
}

#[test]
fn echelon_continuity_maximum_and_simultaneity() {
    let rf = Ref::new().unwrap();
    let mut v = input("A1", "A1_ADMIN");
    let r = calculate(&rf, &v);
    // 3 ans après nomination : deux ordres aboutissent au G13/E6.
    // À égalité : avancement en grade puis avancement en échelon.
    let same_day: Vec<_> = r
        .carriere
        .iter()
        .filter(|e| e.date == date("2031-09-01"))
        .collect();
    assert_eq!(same_day.len(), 2);
    event(same_day[0], "2031-09-01", "AVANCEMENT_GRADE", "13", 5, 395);
    event(
        same_day[1],
        "2031-09-01",
        "AVANCEMENT_ECHELON",
        "13",
        6,
        410,
    );
    assert_eq!((same_day[0].ordre, same_day[1].ordre), (1, 2));
    let e = r
        .carriere
        .iter()
        .find(|e| e.date == date("2034-09-01"))
        .unwrap();
    event(e, "2034-09-01", "AVANCEMENT_GRADE", "14", 7, 455);
    // Échéance conservée après changement de grade hors maximum.
    let e = r
        .carriere
        .iter()
        .find(|e| e.date == date("2035-09-01"))
        .unwrap();
    event(e, "2035-09-01", "AVANCEMENT_ECHELON", "14", 8, 470);
    let e = r
        .carriere
        .iter()
        .find(|e| e.date == date("2039-09-01"))
        .unwrap();
    event(e, "2039-09-01", "AVANCEMENT_ECHELON", "14", 10, 500);
    let e = r
        .carriere
        .iter()
        .find(|e| e.date == date("2040-09-01"))
        .unwrap();
    event(e, "2040-09-01", "PROMOTION", "15", 11, 530);
    assert!(!r
        .carriere
        .iter()
        .any(|e| e.date > date("2040-09-01") && e.date < date("2048-09-01")));
    // Avec 24 ans de périodes antérieures, G12/E9 acquis avant nomination.
    // G13/E9 à l'avancement, reprise de la cadence à +24 mois seulement.
    v.naissance = "1960-06-15".into();
    v.periodes = vec![period("2002-09-01", "2026-09-01")];
    let full = calculate(&rf, &v);
    let e = full
        .carriere
        .iter()
        .find(|e| e.date == date("2028-09-01"))
        .unwrap();
    event(e, "2028-09-01", "NOMINATION_DEFINITIVE", "12", 9, 425);
    assert!(!full
        .carriere
        .iter()
        .any(|e| e.date > date("2028-09-01") && e.date < date("2031-09-01")));
    let e = full
        .carriere
        .iter()
        .find(|e| e.date == date("2031-09-01"))
        .unwrap();
    event(e, "2031-09-01", "AVANCEMENT_GRADE", "13", 9, 455);
    let e = full
        .carriere
        .iter()
        .find(|e| e.date == date("2033-09-01"))
        .unwrap();
    event(e, "2033-09-01", "AVANCEMENT_ECHELON", "13", 10, 470);
}

#[test]
fn formation_cumulative_and_delays_in_musical_education() {
    let rf = Ref::new().unwrap();
    // Les dates différentes des 12 et 30 jours ont la même prise d'effet.
    // La validation n'impose pas de jours additionnels ; les 30 incluent les 12.
    let mut v = input("E_B1", "E_B1_ENSEIGNEMENT");
    v.formation_12 = "2054-01-15".into();
    v.formation_30 = "2054-01-31".into();
    let r = calculate(&rf, &v);
    let first = r
        .carriere
        .iter()
        .find(|e| e.situation.grade == "11")
        .unwrap();
    let second = r
        .carriere
        .iter()
        .find(|e| e.situation.grade == "12")
        .unwrap();
    assert_eq!(
        (first.date, second.date),
        (date("2054-02-01"), date("2055-02-01"))
    );
    assert_eq!(
        (first.nature.as_str(), second.nature.as_str()),
        ("AVANCEMENT_GRADE", "AVANCEMENT_GRADE")
    );
    for (sg, last, expected) in [
        ("A1_ADMIN", "16", "2054-02-01"),
        ("A1_ENSEIGNEMENT", "16", "2052-02-01"),
    ] {
        let mut v = input("A1", sg);
        v.formation_12 = "2051-01-15".into();
        v.formation_30 = "2051-01-31".into();
        let r = calculate(&rf, &v);
        let first = r
            .carriere
            .iter()
            .find(|e| e.situation.grade == "15")
            .unwrap();
        let second = r
            .carriere
            .iter()
            .find(|e| e.situation.grade == last)
            .unwrap();
        assert_eq!(
            (first.date, second.date),
            (date("2051-02-01"), date(expected)),
            "{sg}"
        );
    }
}

#[test]
fn exam_admission_not_checked_and_dispense_boundaries() {
    let rf = Ref::new().unwrap();
    // Q08 : pas de contrôle du délai d'admission (3 ans); seuls les
    // contrôles chronologiques du formulaire déjà convenus subsistent.
    for (c, sg, first_after_exam, expected) in [
        ("E_B1", "E_B1_ADMIN", "9", "2035-09-01"),
        ("E_C1", "E_C1_ADMIN", "6", "2035-09-01"),
        ("E_C2", "E_C2_ADMIN", "4", "2034-09-01"),
    ] {
        let mut v = input(c, sg);
        v.examen = "2028-10-15".into();
        let r = calculate(&rf, &v);
        assert_eq!(
            r.carriere
                .iter()
                .find(|e| e.situation.grade == first_after_exam)
                .unwrap()
                .date,
            date(expected)
        );
    }
    for (c, sg, grade, date_dispense, date_later, next_grade, next_date) in [
        (
            "B1",
            "B1_ADMIN",
            "9",
            "2035-07-01",
            "2037-11-15",
            "10",
            "2037-12-01",
        ),
        (
            "E_B1",
            "E_B1_ADMIN",
            "9",
            "2036-09-01",
            "2041-03-15",
            "10",
            "2041-04-01",
        ),
    ] {
        let mut v = input(c, sg);
        v.naissance = "1985-06-15".into();
        v.examen_non_reussi = true;
        let (_, d) = engine::validate(&v, &rf).unwrap();
        let r = engine::calculate(&d, &rf).unwrap();
        let e = r
            .carriere
            .iter()
            .find(|e| e.situation.grade == grade)
            .unwrap();
        assert_eq!(e.date, date(date_dispense));
        assert!(e.detail.contains("Dispense examen"));
        assert_eq!(r.carriere.last().unwrap().situation.grade, grade);
        assert_eq!(r.motif_fin, "EXAMEN_PROMOTION_NON_REUSSI");
        assert!(engine::supplement(&d, &r, &rf)
            .unwrap()
            .0
            .iter()
            .all(|l| l.prime == 0));
        v.examen_non_reussi = false;
        v.examen = date_later.into();
        let late = calculate(&rf, &v);
        assert_eq!(
            late.carriere
                .iter()
                .find(|e| e.situation.grade == grade)
                .unwrap()
                .date,
            date(date_dispense)
        );
        assert_eq!(
            late.carriere
                .iter()
                .find(|e| e.situation.grade == next_grade)
                .unwrap()
                .date,
            date(next_date)
        );
    }
}

#[test]
fn transport_supplement_reference_rules_without_historical_cutoff() {
    let rf = Ref::new().unwrap();
    let mut v = input("C2bis_TRANSPORT", "C2bis_TRANSPORT");
    v.naissance = "1960-06-15".into();
    v.nomination_provisoire = "2000-09-01".into();
    // Nomination définitive 01.09.2002; G7 en 2011; 12 ans en 2014.
    // G7/E9 = 248 au 01.07.2015 (55 ans); différence 320 - 248 = 72.
    let (_, d) = engine::validate(&v, &rf).unwrap();
    let r = engine::calculate(&d, &rf).unwrap();
    let (lines, hyp) = engine::supplement(&d, &r, &rf).unwrap();
    let first = lines.iter().find(|l| l.prime > 0).unwrap();
    event(
        &first.evenement,
        "2015-07-01",
        "SUPPLEMENT_55_ANS",
        "7",
        9,
        248,
    );
    assert_eq!(first.prime, 72);
    assert!(hyp.iter().any(|h| h.contains("12 jours")));
    assert!(!lines.iter().any(|l| l.evenement.date == date("2022-05-01")));
    assert_eq!(r.carriere.last().unwrap().situation.grade, "7");
    assert_eq!(r.motif_fin, "DEUXIEME_EXAMEN_NON_REUSSI");
    // Les 12 ans restent une condition, même si les 55 ans sont déjà acquis.
    v.naissance = "1955-06-01".into();
    let (_, d) = engine::validate(&v, &rf).unwrap();
    let r = engine::calculate(&d, &rf).unwrap();
    let (lines, _) = engine::supplement(&d, &r, &rf).unwrap();
    let first = lines.iter().find(|l| l.prime > 0).unwrap();
    event(
        &first.evenement,
        "2014-09-01",
        "SUPPLEMENT_55_ANS",
        "7",
        9,
        248,
    );
    assert_eq!(first.prime, 72);
    // Formation et rang utile : 12 jours le 15.02.2017, puis deuxième
    // examen (réussite = rang utile) le 15.02.2018. Pas de champ distinct.
    v.naissance = "1960-06-15".into();
    v.formation_12 = "2017-02-15".into();
    v.examen_2 = "2018-02-15".into();
    let (_, d) = engine::validate(&v, &rf).unwrap();
    let r = engine::calculate(&d, &rf).unwrap();
    let (lines, _) = engine::supplement(&d, &r, &rf).unwrap();
    let first = lines.iter().find(|l| l.prime > 0).unwrap();
    event(
        &first.evenement,
        "2017-03-01",
        "SUPPLEMENT_55_ANS",
        "7",
        10,
        257,
    );
    assert_eq!(first.prime, 63);
    let promotion = lines
        .iter()
        .find(|l| l.evenement.situation.grade == "7bis")
        .unwrap();
    event(
        &promotion.evenement,
        "2018-03-01",
        "PROMOTION",
        "7bis",
        9,
        280,
    );
    assert_eq!(promotion.prime, 52);
    assert!(promotion
        .evenement
        .detail
        .contains("Rang utile supposé satisfait"));
    assert_eq!(lines.last().unwrap().prime, 0);
}

// Exemple B1 repris de la fiche de référence communiquée : le supplément
// évolue avec la cible, et ne modifie ni les points de base ni les dates.
#[test]
fn supplement_b1_reference_example() {
    let rf = Ref::new().unwrap();
    let mut v = input("B1", "B1_ADMIN");
    v.naissance = "1969-02-26".into();
    v.nomination_provisoire = "2008-08-01".into();
    let (_, d) = engine::validate(&v, &rf).unwrap();
    let mut r = engine::calculate(&d, &rf).unwrap();
    r.computation.clear();
    r.carriere = [
        ("2022-08-01", "PROMOTION", "11", 9, 365),
        ("2025-08-01", "PROMOTION", "12", 7, 395),
        ("2027-08-01", "AVANCEMENT_ECHELON", "12", 8, 410),
        ("2029-08-01", "AVANCEMENT_ECHELON", "12", 9, 425),
        ("2030-08-01", "PROMOTION", "13", 9, 455),
        ("2032-08-01", "AVANCEMENT_ECHELON", "13", 10, 470),
    ]
    .into_iter()
    .map(|(day, nature, grade, echelon, points)| Event {
        date: date(day),
        ordre: 1,
        nature: nature.into(),
        situation: engine::Situation {
            grade: grade.into(),
            echelon,
            points,
        },
        detail: String::new(),
    })
    .collect();
    let (lines, _) = engine::supplement(&d, &r, &rf).unwrap();
    let expected = [
        ("2022-08-01", 0),
        ("2024-03-01", 60),
        ("2025-08-01", 75),
        ("2027-08-01", 60),
        ("2029-08-01", 45),
        ("2030-08-01", 15),
        ("2032-08-01", 0),
    ];
    assert_eq!(lines.len(), expected.len());
    for (l, (day, prime)) in lines.iter().zip(expected) {
        assert_eq!((l.evenement.date, l.prime), (date(day), prime));
    }
    assert_eq!(lines[1].evenement.nature, "SUPPLEMENT_55_ANS");
    assert_eq!(lines[1].evenement.detail, "55 ans");
    assert_eq!(
        lines
            .iter()
            .filter(|l| l.evenement.nature != "SUPPLEMENT_55_ANS")
            .map(|l| &l.evenement)
            .collect::<Vec<_>>(),
        r.carriere.iter().collect::<Vec<_>>()
    );
}

#[test]
fn supplement_employee_last_grade_and_twenty_years() {
    let rf = Ref::new().unwrap();
    // Situations isolées : on ne veut pas dépendre de l'accessibilité
    // d'un échelon précis dans une carrière complète.
    for &(career, grades, subgroups) in grilles::CAREERS.iter().filter(|c| c.0.starts_with("E_")) {
        let last = *grades.last().unwrap();
        let penultimate = grades[grades.len() - 2];
        let (points, target) = match career {
            "E_A1" => (515, 530),
            "E_A2" => (455, 470),
            "E_B1" => (425, 435),
            "E_C1" => (310, 317),
            "E_C2" => (253, 259),
            _ => panic!("Carrière non auditée: {career}"),
        };
        for subgroup in subgroups {
            let music = subgroup.ends_with("_ENSEIGNEMENT");
            let mut v = input(career, subgroup);
            v.naissance = "1960-06-01".into();
            v.nomination_provisoire = "2008-08-01".into();
            let (_, d) = engine::validate(&v, &rf).unwrap();
            let mut r = engine::calculate(&d, &rf).unwrap();
            r.computation.clear();
            let prior = grilles::expected(career, penultimate, music);
            let final_grid = grilles::expected(career, last, music);
            let mk = |day: &str, grade: &str, echelon: usize, points: i32| Event {
                date: date(day),
                ordre: 1,
                nature: "PROMOTION".into(),
                situation: engine::Situation {
                    grade: grade.into(),
                    echelon,
                    points,
                },
                detail: String::new(),
            };
            r.carriere = vec![
                mk("2027-08-01", penultimate, 3, prior[2]),
                mk("2029-08-01", last, final_grid.len() - 1, points),
                mk("2031-08-01", last, final_grid.len(), target),
            ];
            let (lines, _) = engine::supplement(&d, &r, &rf).unwrap();
            assert_eq!(lines.len(), 4, "{subgroup}");
            assert_eq!(lines[0].prime, 0);
            assert_eq!(lines[1].prime, 0, "20 ans non acquis");
            event(
                &lines[2].evenement,
                "2030-08-01",
                "SUPPLEMENT_55_ANS",
                last,
                final_grid.len() - 1,
                points,
            );
            assert_eq!(lines[2].prime, target - points);
            assert_eq!(lines[3].prime, 0);
        }
    }
}
