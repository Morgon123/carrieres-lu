use crate::engine::*;
use anyhow::Result;
use serde::{Deserialize, Serialize};
use std::collections::{HashMap, HashSet};
pub const WARNING:&str="Projet privé indépendant, non officiel. Simulation, formation et test uniquement. Règles au 1er août 2026, quelles que soient les dates saisies. Résultats indicatifs, sans valeur de décision administrative ; vérification requise.";
pub const NOTE_BASES:&str="Références des règles examinées pour cette carrière, y compris les conditions qui peuvent bloquer sa progression. Les interprétations et conventions de simulation ne constituent pas une validation juridique individuelle.";
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct LegalRef {
    pub libelle: String,
    pub url: String,
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Rubric {
    pub titre: String,
    pub note: String,
    pub references: Vec<LegalRef>,
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Conditions {
    pub hypotheses: Vec<String>,
    pub notes: Vec<String>,
    pub introduction: String,
    pub rubriques: Vec<Rubric>,
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Fiche {
    pub format: i32,
    pub resume: String,
    pub retenues: Vec<Vec<serde_json::Value>>,
    pub lignes: Vec<Vec<String>>,
    pub conditions: String,
    pub fichier: String,
    #[serde(default)]
    pub conditions_structure: Option<Conditions>,
}
/// Keep the calculation record intact. Apply the same formatting to archived
/// and new careers, in the Windows table and in exported PDFs.
pub fn career_lines(f: &Fiche) -> impl Iterator<Item = Vec<String>> + '_ {
    const NOTE: &str = "Examen de promotion supposé réussi";
    let mut seen = false;
    f.lignes.iter().cloned().map(move |mut line| {
        if let Some(remark) = line.get_mut(5) {
            if remark.contains(NOTE) {
                if seen {
                    *remark = remark
                        .split(" — ")
                        .filter_map(|part| {
                            let rest = part
                                .split("; ")
                                .filter(|n| *n != NOTE)
                                .collect::<Vec<_>>()
                                .join("; ");
                            (!rest.is_empty()).then_some(rest)
                        })
                        .collect::<Vec<_>>()
                        .join(" — ");
                }
                seen = true;
            }
        }
        line
    })
}
pub fn entry(d: &Dossier) -> &'static str {
    if d.employee() {
        "Engagement"
    } else {
        "Nomination provisoire"
    }
}
pub fn start(d: &Dossier) -> &'static str {
    if d.employee() {
        "Début de carrière"
    } else {
        "Nomination définitive"
    }
}
pub fn title(d: &Dossier) -> &'static str {
    if d.employee() {
        "Fiche d’indemnité"
    } else {
        "Fiche de traitement"
    }
}
pub fn reference55(d: &Dossier) -> &'static str {
    if d.employee() {
        if d.teaching() {
            "Base : loi du 26.07.2023 relative à l’enseignement musical, art. 90. Dernier grade, 20 ans depuis le début de carrière et âge de 55 ans."
        } else {
            "Base : RGD du 28.07.2017 relatif aux employés communaux, art. 35. Dernier grade accessible, 20 ans depuis le début de carrière et âge de 55 ans. La dispense du second avancement à 50 ans ne vaut pas réussite de l’examen de carrière."
        }
    } else if d.teaching() {
        "Base : loi du 26.07.2023 relative à l’enseignement musical, art. 47 (6)."
    } else {
        "Base indiquée : RGD du 28.07.2017, art. 26 (8), et RGD du 25.03.2022 pour l'extension aux agents de transport. La dispense du second avancement à 50 ans ne vaut pas réussite de l’examen de promotion."
    }
}
pub fn end(d: &Dossier, r: &Career) -> &'static str {
    match r.motif_fin.as_str() {
        "PLAFOND_CARRIERE" => "Dernier échelon du dernier grade atteint.",
        "EXAMEN_PROMOTION_NON_REUSSI" => {
            if d.employee() {
                "Progression bloquée : examen de carrière non réussi."
            } else {
                "Progression bloquée : examen de promotion non réussi."
            }
        }
        _ => "Progression bloquée : deuxième examen de promotion non renseigné.",
    }
}
pub use crate::links::legal_url;
pub fn legal(d: &Dossier, r: &Career, rf: &Ref) -> Result<Vec<Rubric>> {
    let refs: HashMap<_, _> = rows("references_legales.csv")?
        .into_iter()
        .map(|x| (x["id"].clone(), x))
        .collect();
    let links = rows("regles_references.csv")?;
    let c = &r.carriere_id;
    let grades: HashSet<_> = r
        .carriere
        .iter()
        .map(|e| e.situation.grade.as_str())
        .collect();
    let mut transitions = HashSet::new();
    let mut origin = rf.careers[c]["grade_computation"].clone();
    for e in &r.carriere {
        if matches!(e.nature.as_str(), "AVANCEMENT_GRADE" | "PROMOTION") {
            transitions.insert((origin, e.situation.grade.clone()));
            origin = e.situation.grade.clone();
        }
    }
    if r.motif_fin != "PLAFOND_CARRIERE" {
        if let Some(t) = rf.transition(d, c, &origin) {
            transitions.insert((origin, t.destination));
        }
    }
    let eligible: Vec<_> = links
        .iter()
        .filter(|l| {
            let scope = &l["carriere_id"];
            let id = &l["reference_id"];
            let g = &l["grade_origine"];
            let dest = &l["grade_destination"];
            (scope == c
                || scope == if d.employee() { "E_*" } else { "" }
                || (d.teaching() && scope == &d.sous_groupe_id))
                && !(d.teaching()
                    && (id.starts_with("F_")
                        || id.starts_with("EC_")
                        || id.starts_with("CIRC")
                        || id == "L1985_ART22"))
                && matches!(
                    l["statut"].as_str(),
                    "DIRECT" | "APPLICATION" | "INTERPRETATION" | "CONVENTION"
                )
                && !id.is_empty()
                && (dest.is_empty() || transitions.contains(&(g.clone(), dest.clone())))
                && (g.is_empty() || !dest.is_empty() || grades.contains(g.as_str()))
                && id != "R20170814_ART2"
        })
        .collect();
    let mut rubrics = vec![];
    let mut add = |title: &str, rules: &[&str], note: &str| {
        let mut groups: Vec<(String, String, String, Vec<String>)> = vec![];
        for l in &eligible {
            if !rules.contains(&l["regle_id"].as_str()) {
                continue;
            }
            let id = &l["reference_id"];
            let source = &refs[id];
            let url = &source["url"];
            if !url.starts_with("https://") {
                continue;
            }
            let label = crate::links::title(id, &source["intitule"]);
            let article = &source["article"];
            if let Some(x) = groups
                .iter_mut()
                .find(|x| x.0 == label && x.1 == source["intitule"] && x.2 == *url)
            {
                if !x.3.contains(article) {
                    x.3.push(article.clone());
                }
            } else {
                groups.push((
                    label,
                    source["intitule"].clone(),
                    url.clone(),
                    vec![article.clone()],
                ));
            }
        }
        if !groups.is_empty() {
            rubrics.push(Rubric {
                titre: title.into(),
                note: note.into(),
                references: groups
                    .into_iter()
                    .map(|(l, _, url, a)| LegalRef {
                        libelle: format!("{l} : {}", a.join(" ; ")),
                        url,
                    })
                    .collect(),
            });
        }
    };
    add(
        "Classement et grilles indiciaires",
        &[
            "CHAMP_APPLICATION",
            "CLASSIFICATION",
            "STRUCTURE_CARRIERE",
            "TRAITEMENT_BASE",
            "NIVEAUX",
            "GRILLES",
            "ALLONGEMENT",
        ],
        if d.teaching() {
            if d.employee() {
                "Enseignement musical : classement selon l’art. 95 de la loi du 26.07.2023."
            } else {
                "Sous-groupe enseignement musical : professeur de conservatoire, selon les art. 27 et 37 de la loi du 26.07.2023."
            }
        } else {
            ""
        },
    );
    add(
        if d.employee() {
            "Période d’initiation et début de carrière"
        } else {
            "Service provisoire et nomination définitive"
        },
        &[
            "DUREE_SERVICE_PROVISOIRE",
            "ECHELON_SERVICE_PROVISOIRE",
            "NOMINATION_DEFINITIVE",
            "CALCUL_NOMINATION_DEFINITIVE",
            "REDUCTION_SERVICE_PROVISOIRE",
        ],
        "Réduction saisie manuellement ; admissibilité individuelle non contrôlée.",
    );
    add(
        "Bonification d’ancienneté et computation",
        &[
            "BONIFICATION",
            "BONIFICATION_REPORT",
            "BONIFICATION_SERVICE_PROVISOIRE",
            "ECHELON_DEBUT",
            "GRADE_COMPUTATION",
            "TRAITEMENT_INITIAL",
        ],
        "Début fictif : convention de calcul à partir du total des mois retenus.",
    );
    add(
        "Avancements en échelon",
        &["ECHELON_PREMIER", "ECHELON_PERIODIQUE"],
        if d.employee() && !d.teaching() {
            "Cadence appliquée par assimilation au régime des fonctionnaires ; renvoi précis à confirmer."
        } else {
            ""
        },
    );
    let mut note =
        "Classement et simultanéité : méthode de calcul retenue pour la simulation.".to_owned();
    if d.teaching() {
        note.push_str(if d.employee(){" Le délai minimal de 12 mois est conservé comme convention de simulation ; l’art. 77 (2) ne le prévoit pas expressément."}else{" Les grades 15 et 16 sont des avancements en traitement assimilés à des promotions pour l’art. 6bis du statut uniquement. Le délai minimal général de 12 mois entre avancements s’applique, sans délai supplémentaire de 36 mois."});
    }
    add(
        "Avancements en grade et classement",
        &[
            "AVANCEMENT_GENERAL",
            "PROMOTION_SUPERIEUR",
            "DELAI_GENERAL_12_MOIS",
            "DELAI_MINIMAL_GRADE",
            "ANNEES_GRADE",
            "CLASSEMENT_GRADE",
            "ANCIENNETE_ECHELON",
        ],
        &note,
    );
    let mut note = if d.teaching() {
        if d.employee() {
            "Enseignement : aucun examen de carrière requis. "
        } else {
            "Enseignement : 12 jours de formation continue, sans cycle de management public. "
        }
    } else {
        ""
    }
    .to_owned();
    note.push_str("Les conditions présumées remplies ne sont pas vérifiées administrativement.");
    if c == "C2bis_TRANSPORT" {
        note.push_str(" Rang utile présumé si deuxième examen renseigné.");
    }
    let exam_rules = eligible.iter().any(|l| {
        matches!(
            l["regle_id"].as_str(),
            "EXAMEN_PROMOTION" | "EXAMEN_CARRIERE" | "DEUXIEME_EXAMEN"
        ) && !l["grade_destination"].is_empty()
    });
    add(
        "Examens et formations",
        if exam_rules {
            &[
                "EXAMEN_PROMOTION",
                "EXAMEN_CARRIERE",
                "DISPENSE_EXAMEN_50",
                "DEUXIEME_EXAMEN",
                "FORMATION",
            ]
        } else {
            &["FORMATION"]
        },
        &note,
    );
    add(
        "Report des dates",
        &["REPORT_DATE_CONDITION", "DATE_DISPENSE_EXAMEN_50"],
        "Interprétation métier : premier du mois calendaire conservé, sinon mois suivant.",
    );
    add(
        "Supplément personnel à 55 ans",
        &[
            "SUPPLEMENT_55_ANS",
            "SUPPLEMENT_EXAMEN",
            "SUPPLEMENT_REPORT_55",
        ],
        if rf.exam_required(d, c) {
            "La dispense du second avancement à 50 ans ne vaut pas réussite de l’examen requis."
        } else {
            ""
        },
    );
    Ok(rubrics)
}
pub fn is_echelon(e: &Event) -> bool {
    matches!(e.nature.as_str(), "ECHELON_FICTIF" | "AVANCEMENT_ECHELON")
}
pub fn remark(d: &Dossier, r: &Career, rf: &Ref, e: &Event) -> String {
    let mut n = vec![];
    let label = match e.nature.as_str() {
        "DEBUT_FICTIF" => "Début fictif de la carrière",
        "NOMINATION_PROVISOIRE" => entry(d),
        "INITIATION_DEUXIEME_ANNEE" => "Deuxième année d’initiation",
        "NOMINATION_DEFINITIVE" => start(d),
        "AVANCEMENT_GRADE" => {
            if d.employee() {
                "Avancement"
            } else {
                "Avancement en traitement"
            }
        }
        "PROMOTION" => {
            if d.employee() {
                "Avancement"
            } else {
                "Promotion"
            }
        }
        _ => "",
    };
    if !label.is_empty() {
        n.push(label);
    }
    if !e.detail.is_empty() {
        n.push(&e.detail);
    }
    if rf.terminal(&r.carriere_id, &e.situation) {
        n.push("Max.");
    }
    n.join(" — ")
}
pub fn fiche(d: &Dossier, r: &Career, rf: &Ref) -> Result<Fiche> {
    let (lines, extra) = supplement(d, r, rf)?;
    let mut hyp = r.hypotheses.clone();
    for x in extra {
        if !hyp.contains(&x) {
            hyp.push(x);
        }
    }
    let structure = Conditions {
        hypotheses: hyp,
        notes: vec![reference55(d).into(), "Autres accessoires exclus.".into()],
        introduction: NOTE_BASES.into(),
        rubriques: legal(d, r, rf)?,
    };
    let mut plain = vec!["Conditions et hypothèses".to_string()];
    plain.extend(structure.hypotheses.clone());
    plain.extend(structure.notes.clone());
    plain.extend(["".into(), "Bases légales".into(), NOTE_BASES.into()]);
    for x in &structure.rubriques {
        plain.push(x.titre.clone());
        for v in &x.references {
            plain.push(format!("{} — {}", v.libelle, v.url));
        }
        if !x.note.is_empty() {
            plain.push(x.note.clone());
        }
    }
    let retained = r
        .periodes
        .iter()
        .map(|p| {
            vec![
                serde_json::json!(p.periode.employeur),
                serde_json::json!(fr(p.periode.debut)),
                serde_json::json!(fr(p.debut_retenu)),
                serde_json::json!(fr(p.periode.fin)),
                serde_json::json!(fr(p.fin_retenue)),
                serde_json::json!(p.mois / 12),
                serde_json::json!(p.mois % 12),
            ]
        })
        .collect();
    let lines = lines
        .iter()
        .map(|x| {
            let e = &x.evenement;
            let date = fr(e.date);
            let ec = is_echelon(e);
            vec![
                if ec { String::new() } else { date.clone() },
                format!("{}/{}", e.situation.grade, e.situation.echelon),
                if ec { date } else { String::new() },
                e.situation.points.to_string(),
                if x.prime == 0 {
                    String::new()
                } else {
                    x.prime.to_string()
                },
                remark(d, r, rf, e),
            ]
        })
        .collect();
    Ok(Fiche {
        format: 1,
        resume: format!(
            "{} — {}\n{} : {}  |  Bonification : {} a. {} m.  |  Départ fictif : {}\n{}",
            d.nom,
            title(d),
            start(d),
            fr(r.nomination_definitive),
            r.bonification_mois / 12,
            r.bonification_mois % 12,
            fr(r.debut_fictif),
            end(d, r)
        ),
        retenues: retained,
        lignes: lines,
        conditions: plain.join("\n"),
        fichier: if d.employee() {
            "Fiche_indemnite"
        } else {
            "Fiche_de_traitement"
        }
        .into(),
        conditions_structure: Some(structure),
    })
}
pub fn simulate(input: &Input, rf: &Ref) -> Result<(Input, Dossier, Career, Fiche)> {
    let (v, d) = validate(input, rf)?;
    let r = calculate(&d, rf)?;
    let f = fiche(&d, &r, rf)?;
    Ok((v, d, r, f))
}
