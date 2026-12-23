// Attentes indépendantes : calendrier transcrit des règles métier et grilles
// déjà transcrites dans grilles.rs. Aucun appel à Ref::transition,
// Ref::change, Ref::next ou aux helpers de date du moteur pour les attentes.
use super::*;
use chrono::{Datelike, Months};
use std::collections::BTreeSet;

fn months(day: NaiveDate, n: u32) -> NaiveDate {
    day.checked_add_months(Months::new(n)).unwrap()
}
fn month_start(day: NaiveDate) -> NaiveDate {
    day.with_day(1).unwrap()
}
fn effective(day: NaiveDate) -> NaiveDate {
    months(month_start(day), u32::from(day.day() != 1))
}

fn needs_exam(c: &str, music: bool) -> bool {
    !music
        && matches!(
            c,
            "B1" | "C1" | "C2" | "C2bis_MUNICIPAL" | "C2bis_TRANSPORT" | "E_B1" | "E_C1" | "E_C2"
        )
}

// Durées absolues (années), puis intervalles minimaux (années).
// 0 = aucune durée supplémentaire depuis la nomination.
fn schedule(c: &str, music: bool) -> (&'static [u32], &'static [u32], usize) {
    match c {
        "A1" | "A2" if music => (&[3, 6, 12, 20], &[0, 1, 1, 1], 4),
        "A1" | "A2" => (&[3, 6, 12, 20], &[0, 1, 3, 3], 2),
        "B1" | "C2bis_TRANSPORT" => (&[3, 6, 9, 12, 0, 20], &[0, 1, 1, 3, 3, 3], 3),
        "C1" | "C2" | "C2bis_MUNICIPAL" => (&[3, 6, 12, 20], &[0, 1, 3, 3], 2),
        "E_A1" | "E_A2" => (&[4, 7, 20], &[0, 1, 1], 2),
        "E_B1" => (&[4, 7, 11, 19, 25], &[0, 1, 1, 1, 1], 3),
        "E_C1" => (&[4, 7, 19], &[0, 1, 1], 2),
        "E_C2" => (&[3, 6, 19], &[0, 1, 1], 2),
        _ => panic!("Carrière non auditée : {c}"),
    }
}

struct ExpectedChange {
    when: NaiveDate,
    grade: usize,
    nature: &'static str,
    dispense: bool,
}
fn expected_changes(
    c: &str,
    music: bool,
    d: &engine::Dossier,
    definitive: NaiveDate,
) -> (Vec<ExpectedChange>, &'static str) {
    let (years, gaps, general) = schedule(c, music);
    let mut changes = Vec::new();
    let mut previous = definitive;
    let required = needs_exam(c, music);
    let exam = d.examen.map(effective);
    let mut waiver = months(effective(d.naissance), 600);
    if c.starts_with("E_") {
        waiver = waiver.max(months(definitive, 96));
    }
    for i in 0..years.len() {
        let mut day = months(definitive, 12 * years[i]).max(months(previous, 12 * gaps[i]));
        let mut dispense = false;
        if required && i == 1 {
            if d.examen_non_reussi {
                day = day.max(waiver);
                dispense = true;
            } else if let Some(exam) = exam {
                // Première échéance entre réussite et dispense.
                dispense = day.max(waiver) < day.max(exam);
                day = day.max(exam.min(waiver));
            }
        } else if required && i > 1 {
            if d.examen_non_reussi {
                return (changes, "EXAMEN_PROMOTION_NON_REUSSI");
            }
            if let Some(exam) = exam {
                day = day.max(exam);
            }
        }
        let training = if i == years.len() - 1 {
            d.formation_30
        } else if ((!c.starts_with("E_") || c == "E_B1") && i == general)
            || (c == "A1" && music && i == 2)
        {
            d.formation_12
        } else {
            None
        };
        if let Some(training) = training {
            day = day.max(effective(training));
        }
        if c == "C2bis_TRANSPORT" && i == 3 {
            let Some(second) = d.examen_2 else {
                return (changes, "DEUXIEME_EXAMEN_NON_REUSSI");
            };
            day = day.max(effective(second));
        }
        changes.push(ExpectedChange {
            when: day,
            grade: i + 1,
            nature: if music || i < general {
                "AVANCEMENT_GRADE"
            } else {
                "PROMOTION"
            },
            dispense,
        });
        previous = day;
    }
    (changes, "PLAFOND_CARRIERE")
}

// Indices d'échelon à partir de zéro, pour comparer les deux ordres.
fn classified(source: &[i32], step: usize, target: &[i32]) -> usize {
    let last = step + 1 == source.len();
    let reference = source[(step + 1).min(source.len() - 1)];
    let above = target.iter().filter(|&&p| p <= reference).count();
    (above + usize::from(last)).min(target.len() - 1)
}

#[derive(Default, Debug)]
struct Coverage {
    scenarios: usize,
    events: usize,
    supplement_days: usize,
    promotion_first: usize,
    echelon_first: usize,
    ties: usize,
    no_effect: usize,
    restart: usize,
    capped_initial: usize,
}

fn check_event(
    e: &Event,
    day: NaiveDate,
    nature: &str,
    grade: &str,
    grid: &[i32],
    step: usize,
    context: &str,
) {
    assert_eq!(
        (
            e.date,
            e.nature.as_str(),
            e.situation.grade.as_str(),
            e.situation.echelon,
            e.situation.points
        ),
        (day, nature, grade, step + 1, grid[step]),
        "{context}"
    );
}

fn check_base(
    r: &Career,
    grades: &[&str],
    grids: &[Vec<i32>],
    changes: &[ExpectedChange],
    definitive: NaiveDate,
    fictive: NaiveDate,
    coverage: &mut Coverage,
    ctx: &str,
) {
    // Commutation vers la carrière définitive : tout événement fictif strictement
    // antérieur, puis l'éventuel échelon concomitant à la nomination.
    let mut grade = 0;
    let mut step = 2;
    let mut due = Some(months(fictive, 12));
    let mut events = r.computation.iter();
    check_event(
        events.next().unwrap(),
        fictive,
        "DEBUT_FICTIF",
        grades[0],
        &grids[0],
        step,
        ctx,
    );
    while let Some(day) = due.filter(|d| *d < definitive) {
        step += 1;
        check_event(
            events.next().unwrap(),
            day,
            "ECHELON_FICTIF",
            grades[0],
            &grids[0],
            step,
            ctx,
        );
        due = (step + 1 < grids[0].len()).then(|| months(day, 24));
    }
    assert!(
        events.next().is_none(),
        "{ctx}: événement fictif supplémentaire"
    );
    coverage.capped_initial += usize::from(due.is_none());
    let mut actual = r.carriere.iter();
    let entry = date("2026-09-01");
    let employee = r.carriere_id.starts_with("E_");
    check_event(
        actual.next().unwrap(),
        entry,
        "NOMINATION_PROVISOIRE",
        grades[0],
        &grids[0],
        if employee { 2 } else { 3 },
        ctx,
    );
    if employee && definitive > months(entry, 12) {
        check_event(
            actual.next().unwrap(),
            months(entry, 12),
            "INITIATION_DEUXIEME_ANNEE",
            grades[0],
            &grids[0],
            3,
            ctx,
        );
    }
    check_event(
        actual.next().unwrap(),
        definitive,
        "NOMINATION_DEFINITIVE",
        grades[0],
        &grids[0],
        step,
        ctx,
    );
    // Ordre et dates attendues déduits des échéances, non des événements du moteur.
    let mut transitions = changes.iter().peekable();
    while due.is_some() || transitions.peek().is_some() {
        if let Some(day) = due.filter(|day| transitions.peek().is_none_or(|t| *day < t.when)) {
            step += 1;
            check_event(
                actual
                    .next()
                    .unwrap_or_else(|| panic!("{ctx}: échelon absent")),
                day,
                "AVANCEMENT_ECHELON",
                grades[grade],
                &grids[grade],
                step,
                ctx,
            );
            due = (step + 1 < grids[grade].len()).then(|| months(day, 24));
            continue;
        }
        let t = transitions.next().unwrap();
        let day = t.when;
        let origin = &grids[grade];
        let target = &grids[t.grade];
        let a = classified(origin, step, target);
        let mut first = actual
            .next()
            .unwrap_or_else(|| panic!("{ctx}: changement absent"));
        if due == Some(day) {
            let a_final = (a + 1).min(target.len() - 1);
            let b_final = classified(origin, step + 1, target);
            if a_final >= b_final {
                coverage.promotion_first += 1;
                coverage.ties += usize::from(a_final == b_final);
                check_event(first, day, t.nature, grades[t.grade], target, a, ctx);
                let e = actual.next().unwrap();
                check_event(
                    e,
                    day,
                    "AVANCEMENT_ECHELON",
                    grades[t.grade],
                    target,
                    a_final,
                    ctx,
                );
                if a == a_final {
                    coverage.no_effect += 1;
                    assert!(e.detail.contains("Sans effet"), "{ctx}");
                }
                step = a_final;
            } else {
                coverage.echelon_first += 1;
                check_event(
                    first,
                    day,
                    "AVANCEMENT_ECHELON",
                    grades[grade],
                    origin,
                    step + 1,
                    ctx,
                );
                first = actual.next().unwrap();
                check_event(first, day, t.nature, grades[t.grade], target, b_final, ctx);
                step = b_final;
            }
            due = Some(months(day, 24));
        } else {
            check_event(first, day, t.nature, grades[t.grade], target, a, ctx);
            step = a;
            if due.is_none() && step + 1 < target.len() {
                coverage.restart += 1;
                due = Some(months(day, 24));
            }
        }
        assert_eq!(
            first.detail.contains("Dispense examen"),
            t.dispense,
            "{ctx}"
        );
        grade = t.grade;
        if step + 1 == target.len() {
            due = None;
        }
    }
    assert!(actual.next().is_none(), "{ctx}: événement inattendu");
    assert_eq!(step + 1, grids[grade].len(), "{ctx}");
    coverage.events += r.computation.len() + r.carriere.len();
}

fn check_supplement(
    rf: &Ref,
    d: &engine::Dossier,
    r: &Career,
    grades: &[&str],
    grids: &[Vec<i32>],
    coverage: &mut Coverage,
    ctx: &str,
) {
    let employee = r.carriere_id.starts_with("E_");
    let transport = r.carriere_id == "C2bis_TRANSPORT";
    let required = needs_exam(&r.carriere_id, d.teaching());
    let age = months(month_start(d.naissance), 661);
    let twenty = months(r.nomination_definitive, 240);
    let twelve = months(r.nomination_definitive, 144);
    let exam = d.examen.map(effective);
    let training = d.formation_12.map(effective);
    let (lines, _) = engine::supplement(d, r, rf).unwrap();
    let base: Vec<_> = r
        .computation
        .iter()
        .chain(
            r.carriere
                .iter()
                .filter(|e| e.date >= r.nomination_definitive),
        )
        .collect();
    assert_eq!(
        lines
            .iter()
            .filter(|l| l.evenement.nature != "SUPPLEMENT_55_ANS")
            .map(|l| &l.evenement)
            .collect::<Vec<_>>(),
        base,
        "{ctx}"
    );
    assert!(
        lines
            .windows(2)
            .all(|p| (p[0].evenement.date, p[0].evenement.ordre)
                < (p[1].evenement.date, p[1].evenement.ordre)),
        "{ctx}"
    );
    let mut dates: BTreeSet<_> = base.iter().map(|e| e.date).collect();
    dates.insert(age);
    if employee {
        dates.insert(twenty);
    }
    if transport {
        dates.insert(twelve);
        dates.extend(training);
    }
    if required {
        dates.extend(exam);
    }
    // Toute ligne de supplément doit coïncider avec une échéance pertinente,
    // y compris si aucun événement de carrière n'est produit ce jour-là.
    assert!(
        lines.iter().all(|l| dates.contains(&l.evenement.date)),
        "{ctx}"
    );
    for day in dates {
        let state = base.iter().rev().find(|e| e.date <= day);
        let displayed = lines.iter().rev().find(|l| l.evenement.date <= day);
        let eligible = day >= age
            && day >= r.nomination_definitive
            && (!required || (!d.examen_non_reussi && exam.is_none_or(|e| day >= e)));
        let expected = match state.filter(|_| eligible) {
            Some(e) => {
                let idx = grades.iter().position(|g| *g == e.situation.grade).unwrap();
                let last = grades.len() - 1;
                let target = if employee {
                    (idx == last && day >= twenty).then_some(last)
                } else if transport && e.situation.grade == "7" {
                    (day >= twelve && training.is_none_or(|f| f <= day)).then_some(idx + 1)
                } else if idx == last - 2 {
                    Some(last - 1)
                } else if idx >= last - 1 {
                    Some(last)
                } else {
                    None
                };
                target.map_or(0, |i| {
                    (grids[i].last().unwrap() - e.situation.points).max(0)
                })
            }
            None => 0,
        };
        assert_eq!(
            displayed.map_or(0, |l| l.prime),
            expected,
            "{ctx}: supplément au {day}"
        );
        if let (Some(e), Some(l)) = (state, displayed) {
            assert_eq!(
                l.evenement.situation, e.situation,
                "{ctx}: classement avec supplément au {day}"
            );
        }
        coverage.supplement_days += 1;
    }
}

#[test]
fn combined_career_scenarios_all_subgroups() {
    let rf = Ref::new().unwrap();
    let mut coverage = Coverage::default();
    for &(c, grades, subgroups) in grilles::CAREERS {
        for subgroup in subgroups {
            let music = subgroup.ends_with("_ENSEIGNEMENT");
            let required = needs_exam(c, music);
            let grids = grades
                .iter()
                .map(|g| grilles::expected(c, g, music))
                .collect::<Vec<_>>();
            // 3 profils d'ancienneté, 3 dates de naissance (dont 29 février),
            // 5 profils de conditions (présumées, réussite précoce/tardive,
            // échec, formation tardive). Certaines combinaisons convergent.
            for (birth, birth_tag) in [
                ("1970-01-01", "jour1"),
                ("1972-02-29", "bissextile"),
                ("1985-06-15", "jour15"),
            ] {
                for seniority in 0..3 {
                    for condition in 0..5 {
                        let ctx = format!(
                            "{subgroup}/{birth_tag}/ancienneté={seniority}/conditions={condition}"
                        );
                        let mut v = input(c, subgroup);
                        v.naissance = birth.into();
                        let (prior, fictive) = match seniority {
                            0 => (0, date("2026-09-01")),
                            1 => {
                                // 29 + 17 + 0 = 46 mois; fin à la date d'entrée.
                                v.reduction = "6".into();
                                v.periodes = vec![
                                    period("2018-03-15", "2020-08-20"),
                                    period("2021-02-01", "2022-06-12"),
                                    period("2026-08-31", "2026-09-01"),
                                ];
                                (46, date("2022-11-01"))
                            }
                            _ => {
                                v.duree_service =
                                    if c.starts_with("E_") { "24" } else { "36" }.into();
                                v.reduction = "12".into();
                                v.periodes = vec![period("2004-01-01", "2026-09-01")];
                                (272, date("2004-01-01"))
                            }
                        };
                        if required {
                            match condition {
                                1 => v.examen = "2029-01-01".into(),
                                2 => v.examen = "2041-03-15".into(),
                                3 => v.examen_non_reussi = true,
                                _ => (),
                            }
                        }
                        if c == "C2bis_TRANSPORT" && matches!(condition, 1 | 2 | 4) {
                            v.examen_2 = if condition == 1 {
                                "2029-01-02"
                            } else {
                                "2055-02-15"
                            }
                            .into();
                        }
                        if matches!(condition, 2 | 4) {
                            // Le même mois de prise d'effet pour les 12 et 30 jours.
                            let (years, _, _) = schedule(c, music);
                            if !c.starts_with("E_") || c == "E_B1" {
                                v.formation_12 = "2054-01-15".into();
                            }
                            v.formation_30 = if years.last() == Some(&25) {
                                "2059-01-31"
                            } else {
                                "2054-01-31"
                            }
                            .into();
                        }
                        let (_, d) =
                            engine::validate(&v, &rf).unwrap_or_else(|e| panic!("{ctx}: {e}"));
                        let r = engine::calculate(&d, &rf).unwrap_or_else(|e| panic!("{ctx}: {e}"));
                        let service = v.duree_service.parse::<u32>().unwrap()
                            - v.reduction.parse::<u32>().unwrap();
                        let def = months(date("2026-09-01"), service);
                        assert_eq!(
                            (r.nomination_definitive, r.debut_fictif, r.bonification_mois),
                            (def, fictive, service as i32 + prior),
                            "{ctx}"
                        );
                        let (changes, reason) = expected_changes(c, music, &d, def);
                        assert_eq!(r.motif_fin, reason, "{ctx}");
                        check_base(
                            &r,
                            grades,
                            &grids,
                            &changes,
                            def,
                            fictive,
                            &mut coverage,
                            &ctx,
                        );
                        check_supplement(&rf, &d, &r, grades, &grids, &mut coverage, &ctx);
                        coverage.scenarios += 1;
                    }
                }
            }
        }
    }
    assert_eq!(coverage.scenarios, 34 * 3 * 3 * 5);
    assert!(
        coverage.promotion_first > 0
            && coverage.ties > 0
            && coverage.restart > 0
            && coverage.capped_initial > 0
    );
    println!("Combinaisons : {coverage:#?}");
}

#[test]
fn late_exam_opens_supplement_without_retroactivity() {
    let rf = Ref::new().unwrap();
    let mut v = input("C1", "C1_ADMIN");
    v.naissance = "1969-02-26".into();
    v.nomination_provisoire = "2008-08-01".into();
    v.examen = "2025-02-15".into();
    let (_, d) = engine::validate(&v, &rf).unwrap();
    let r = engine::calculate(&d, &rf).unwrap();
    let (lines, _) = engine::supplement(&d, &r, &rf).unwrap();
    let i = lines.iter().position(|l| l.prime > 0).unwrap();
    // À 50 ans, dispense; à 55 ans, toujours pas de réussite.
    // 01.03.2025 : G6/E11 = 261, échelon suivant 270;
    // classement en G7bis/E9 = 280, plafond G8bis = 348.
    event(
        &lines[i - 1].evenement,
        "2025-03-01",
        "PROMOTION",
        "7bis",
        9,
        280,
    );
    assert_eq!(lines[i - 1].prime, 0);
    event(
        &lines[i].evenement,
        "2025-03-01",
        "SUPPLEMENT_55_ANS",
        "7bis",
        9,
        280,
    );
    assert_eq!(lines[i].prime, 68);
    assert_eq!(lines.last().unwrap().prime, 0);
}

// Chaque état ayant encore un échelon à acquérir : les deux ordres sont
// comparés aux grilles transcrites, indépendamment de la date de promotion.
#[test]
fn simultaneous_grade_and_echelon_all_classifications() {
    let rf = Ref::new().unwrap();
    let mut counts = [0; 3]; // égalité, grade d'abord, échelon d'abord
    let mut echelon_first = Vec::new();
    for &(career, grades, _) in grilles::CAREERS {
        for pair in grades.windows(2) {
            let (origin, destination) = (pair[0], pair[1]);
            let source = grilles::expected(career, origin, false);
            let target = grilles::expected(career, destination, false);
            // Au maximum du grade, aucune échéance biennale n'est en attente.
            for step in 0..source.len() - 1 {
                let initial = engine::Situation {
                    grade: origin.into(),
                    echelon: step + 1,
                    points: source[step],
                };
                let a1 = classified(&source, step, &target);
                let a2 = (a1 + 1).min(target.len() - 1);
                let b1 = step + 1;
                let b2 = classified(&source, b1, &target);
                let actual_a1 = rf.change(career, &initial, destination).unwrap();
                let actual_a2 = rf.next(career, &actual_a1).unwrap();
                let actual_b1 = rf.next(career, &initial).unwrap();
                let actual_b2 = rf.change(career, &actual_b1, destination).unwrap();
                let ctx = format!("{career}/{origin}/{} -> {destination}", step + 1);
                for (actual, grade, grid, index) in [
                    (&actual_a1, destination, &target, a1),
                    (&actual_a2, destination, &target, a2),
                    (&actual_b1, origin, &source, b1),
                    (&actual_b2, destination, &target, b2),
                ] {
                    assert_eq!(
                        (actual.grade.as_str(), actual.echelon, actual.points),
                        (grade, index + 1, grid[index]),
                        "{ctx}"
                    );
                }
                match a2.cmp(&b2) {
                    std::cmp::Ordering::Equal => counts[0] += 1,
                    std::cmp::Ordering::Greater => counts[1] += 1,
                    std::cmp::Ordering::Less => {
                        counts[2] += 1;
                        echelon_first.push((
                            career,
                            origin,
                            step + 1,
                            destination,
                            target[a2],
                            target[b2],
                        ));
                    }
                }
            }
        }
    }
    assert_eq!(counts, [436, 54, 3]);
    assert_eq!(
        echelon_first,
        vec![
            ("C2bis_TRANSPORT", "7bis", 2, "8", 230, 239),
            ("C2bis_TRANSPORT", "7bis", 11, "8", 320, 332),
            ("C2bis_TRANSPORT", "8", 8, "8bis", 286, 296),
        ]
    );
    println!(
        "493 états concomitants théoriques : {} égalités, {} grade d'abord, {} échelon d'abord.",
        counts[0], counts[1], counts[2]
    );
}

// Témoins de carrières complètes : antériorité en mois, date de simultanéité,
// grade/échelon avant le changement, destination, points des deux ordres.
// Dates de départ communes : entrée le 01.09.2026, nomination le 01.09.2028.
// La recherche de témoins ne constitue pas un oracle de calcul : toutes
// les échéances et les deux classements sont ensuite vérifiés séparément.
#[test]
fn simultaneous_unequal_orders_in_complete_careers() {
    let rf = Ref::new().unwrap();
    let witnesses = [
        ("A2", 96, "2031-09-01", "10", 9, "11", 380, 365),
        ("B1", 36, "2034-09-01", "8", 7, "9", 290, 278),
        ("B1", 36, "2040-09-01", "10", 9, "11", 380, 365),
        ("B1", 120, "2031-09-01", "7", 10, "8", 287, 275),
        ("C1", 36, "2040-09-01", "6", 11, "7bis", 290, 280),
        ("C1", 72, "2031-09-01", "4", 8, "5", 226, 217),
        ("C2", 24, "2031-09-01", "2", 6, "3", 174, 167),
        ("C2bis_TRANSPORT", 48, "2031-09-01", "3", 7, "5", 199, 190),
        ("C2bis_TRANSPORT", 48, "2043-09-01", "7bis", 10, "8", 320, 311),
        ("C2bis_TRANSPORT", 96, "2043-09-01", "7bis", 11, "8", 320, 332),
        ("C2bis_MUNICIPAL", 48, "2031-09-01", "3", 7, "5", 199, 190),
        ("E_A2", 84, "2032-09-01", "10", 9, "11", 380, 365),
        ("E_B1", 24, "2035-09-01", "8", 7, "9", 290, 278),
        ("E_B1", 108, "2032-09-01", "7", 10, "8", 287, 275),
        ("E_C1", 60, "2032-09-01", "4", 8, "5", 226, 217),
        ("E_C2", 24, "2031-09-01", "2", 6, "3", 174, 167),
    ];
    let entry = date("2026-09-01");
    let def = date("2028-09-01");
    let mut coverage = Coverage::default();
    let mut witness_counts = [0; 2];
    for (career, prior, day, origin, step, destination, a, b) in witnesses {
        let (_, grades, subgroups) = grilles::CAREERS
            .iter()
            .find(|(c, _, _)| *c == career)
            .copied()
            .unwrap();
        let fictive = entry.checked_sub_months(Months::new(prior)).unwrap();
        let birth = fictive.checked_sub_months(Months::new(216)).unwrap();
        for subgroup in subgroups {
            let music = subgroup.ends_with("_ENSEIGNEMENT");
            let grids = grades
                .iter()
                .map(|g| grilles::expected(career, g, music))
                .collect::<Vec<_>>();
            let mut v = input(career, subgroup);
            v.naissance = birth.to_string();
            v.periodes = vec![period(&fictive.to_string(), &entry.to_string())];
            if career == "C2bis_TRANSPORT" {
                v.examen_2 = "2040-09-01".into();
            }
            let (_, d) = engine::validate(&v, &rf).unwrap();
            let r = engine::calculate(&d, &rf).unwrap();
            let ctx = format!("{subgroup}/{origin}/{step} -> {destination}/{day}");
            assert_eq!(r.debut_fictif, fictive, "{ctx}");
            assert_eq!(r.nomination_definitive, def, "{ctx}");
            let (changes, reason) = expected_changes(career, music, &d, def);
            assert_eq!(r.motif_fin, reason, "{ctx}");
            check_base(&r, grades, &grids, &changes, def, fictive, &mut coverage, &ctx);
            check_supplement(&rf, &d, &r, grades, &grids, &mut coverage, &ctx);

            let day = date(day);
            let i = r.carriere.iter().position(|e| e.date == day).unwrap();
            let old = &r.carriere[i - 1].situation;
            let source = grilles::expected(career, origin, music);
            let target = grilles::expected(career, destination, music);
            assert_eq!(
                (old.grade.as_str(), old.echelon, old.points),
                (origin, step, source[step - 1]),
                "{ctx}"
            );
            let a1 = classified(&source, step - 1, &target);
            let a2 = (a1 + 1).min(target.len() - 1);
            let b2 = classified(&source, step, &target);
            assert_eq!((target[a2], target[b2]), (a, b), "{ctx}");
            let first = &r.carriere[i];
            let second = &r.carriere[i + 1];
            assert_eq!((first.date, second.date, first.ordre, second.ordre), (day, day, 1, 2), "{ctx}");
            assert_eq!((second.situation.grade.as_str(), second.situation.points), (destination, a.max(b)), "{ctx}");
            if a > b {
                witness_counts[0] += 1;
                assert_eq!(first.situation.grade, destination, "{ctx}");
                assert_eq!(second.nature, "AVANCEMENT_ECHELON", "{ctx}");
            } else {
                witness_counts[1] += 1;
                assert_eq!(first.nature, "AVANCEMENT_ECHELON", "{ctx}");
                assert!(matches!(second.nature.as_str(), "PROMOTION" | "AVANCEMENT_GRADE"), "{ctx}");
            }
            // Les deux exemples pivots gardent aussi leurs états intermédiaires
            // explicites afin d'éviter une régression dans l'ordre des lignes.
            if career == "B1" && origin == "7" {
                event(first, "2031-09-01", "AVANCEMENT_GRADE", "8", 9, 275);
                event(second, "2031-09-01", "AVANCEMENT_ECHELON", "8", 10, 287);
            }
            if career == "C2bis_TRANSPORT" && origin == "7bis" && step == 11 {
                event(first, "2043-09-01", "AVANCEMENT_ECHELON", "7bis", 12, 310);
                event(second, "2043-09-01", "PROMOTION", "8", 14, 332);
            }
        }
    }
    assert_eq!(witness_counts, [39, 1]);
    println!("16 états distincts réalisables dans les simulations, {} témoins grade d'abord et {} échelon d'abord répartis entre sous-groupes.", witness_counts[0], witness_counts[1]);
}
