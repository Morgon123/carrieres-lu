//! Port of app/engine/{calcul,accessoires}.py. The Python engine remains the test oracle.
use anyhow::{anyhow, bail, ensure, Result};
use chrono::{Datelike, NaiveDate};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, BTreeSet, HashMap};
pub type Date = NaiveDate;
pub type Row = HashMap<String, String>;
pub const CATALOGUE: &[(&str, &str)] = &[
    ("carrieres.csv", include_str!("../../data/carrieres.csv")),
    (
        "sous_groupes.csv",
        include_str!("../../data/sous_groupes.csv"),
    ),
    ("grades.csv", include_str!("../../data/grades.csv")),
    ("echelons.csv", include_str!("../../data/echelons.csv")),
    (
        "avancements.csv",
        include_str!("../../data/avancements.csv"),
    ),
    (
        "references_legales.csv",
        include_str!("../../data/references_legales.csv"),
    ),
    (
        "regles_references.csv",
        include_str!("../../data/regles_references.csv"),
    ),
];
pub fn rows(name: &str) -> Result<Vec<Row>> {
    let data = CATALOGUE
        .iter()
        .find(|x| x.0 == name)
        .ok_or_else(|| anyhow!("Catalogue absent"))?
        .1;
    Ok(csv::ReaderBuilder::new()
        .delimiter(b';')
        .from_reader(data.trim_start_matches('\u{feff}').as_bytes())
        .deserialize()
        .collect::<std::result::Result<_, _>>()?)
}
pub fn catalogue_hash() -> String {
    // All catalogue bytes are compiled into the executable.
    static HASH: std::sync::LazyLock<String> = std::sync::LazyLock::new(|| {
        let mut h = Sha256::new();
        for (n, v) in CATALOGUE {
            h.update(n.as_bytes());
            h.update([0]);
            h.update(Sha256::digest(v.as_bytes()));
        }
        format!("{:x}", h.finalize())
    });
    HASH.clone()
}
#[derive(Debug)]
pub struct DateLimit;
impl std::fmt::Display for DateLimit {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("Les dates dépassent les limites du calcul.")
    }
}
impl std::error::Error for DateLimit {}
pub fn add_months(d: Date, n: i32) -> Result<Date> {
    ensure!(d.day() == 1, "La date doit être le premier du mois.");
    let m = d.year() * 12 + d.month() as i32 - 1 + n;
    let y = m.div_euclid(12);
    ensure!((1..=9999).contains(&y), DateLimit);
    Date::from_ymd_opt(y, m.rem_euclid(12) as u32 + 1, 1)
        .ok_or_else(|| anyhow!("Date hors limites"))
}
pub fn first(d: Date) -> Date {
    d.with_day(1).unwrap()
}
pub fn report(d: Date) -> Result<Date> {
    if d.day() == 1 {
        Ok(d)
    } else {
        add_months(first(d), 1)
    }
}
pub fn duration(a: Date, b: Date) -> Result<i32> {
    ensure!(a <= b, "La fin précède le début.");
    let (a, b) = (report(a)?, report(b)?);
    Ok((b.year() - a.year()) * 12 + b.month() as i32 - a.month() as i32)
}
pub fn parse_date(s: &str) -> Result<Date> {
    let d = if s.len() == 10 && s.as_bytes().get(2) == Some(&b'-') {
        Date::parse_from_str(s, "%d-%m-%Y")
    } else if s.len() == 8 && s.bytes().all(|c| c.is_ascii_digit()) {
        Date::parse_from_str(s, "%d%m%Y")
    } else if s.len() == 10 {
        Date::parse_from_str(s, "%Y-%m-%d")
    } else {
        bail!("Date complète et valide requise (JJ-MM-AAAA).")
    }?;
    ensure!((1..=9999).contains(&d.year()), "Date hors limites");
    Ok(d)
}
pub fn fr(d: Date) -> String {
    d.format("%d-%m-%Y").to_string()
}
pub fn management(id: &str) -> bool {
    id.starts_with("A1_") && id != "A1_ENSEIGNEMENT"
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct PeriodInput {
    pub employeur: String,
    pub debut: String,
    pub fin: String,
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Input {
    pub statut: String,
    pub matricule: String,
    pub nom: String,
    pub prenom: String,
    pub naissance: String,
    pub nomination_provisoire: String,
    pub groupe: String,
    pub sous_groupe_id: String,
    pub duree_service: String,
    pub reduction: String,
    pub examen: String,
    pub examen_non_reussi: bool,
    pub examen_2: String,
    pub formation_12: String,
    pub formation_30: String,
    pub periodes: Vec<PeriodInput>,
}
impl Default for Input {
    fn default() -> Self {
        Self {
            statut: "FONCTIONNAIRE".into(),
            matricule: String::new(),
            nom: String::new(),
            prenom: String::new(),
            naissance: String::new(),
            nomination_provisoire: String::new(),
            groupe: String::new(),
            sous_groupe_id: String::new(),
            duree_service: "24".into(),
            reduction: "0".into(),
            examen: String::new(),
            examen_non_reussi: false,
            examen_2: String::new(),
            formation_12: String::new(),
            formation_30: String::new(),
            periodes: vec![],
        }
    }
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Person {
    pub matricule: String,
    pub nom: String,
    pub prenom: String,
    pub naissance: String,
}
pub fn text_valid(s: &str, n: usize) -> bool {
    s.chars().count() <= n
        && !s
            .chars()
            .any(|c| c.is_control() || c == '\u{fffe}' || c == '\u{ffff}')
}
impl Input {
    pub fn person(&self) -> Result<Person> {
        ensure!(
            self.matricule.len() == 13 && self.matricule.bytes().all(|x| x.is_ascii_digit()),
            "Matricule : exactement 13 chiffres obligatoires."
        );
        let (n, p) = (self.nom.trim(), self.prenom.trim());
        ensure!(
            !n.is_empty()
                && !p.is_empty()
                && text_valid(n, 100)
                && text_valid(p, 100)
                && n.chars().count() + p.chars().count() <= 199,
            "Nom et prénom obligatoires (100 caractères chacun, 199 au total)."
        );
        Ok(Person {
            matricule: self.matricule.clone(),
            nom: n.into(),
            prenom: p.into(),
            naissance: parse_date(&self.naissance)?.to_string(),
        })
    }
    pub fn set_person(&mut self, p: &Person) {
        self.matricule = p.matricule.clone();
        self.nom = p.nom.clone();
        self.prenom = p.prenom.clone();
        self.naissance = p.naissance.clone();
    }
    pub fn canonical(&self) -> Result<Self> {
        let mut v = self.clone();
        v.set_person(&self.person()?);
        for s in [
            &mut v.nomination_provisoire,
            &mut v.examen,
            &mut v.examen_2,
            &mut v.formation_12,
            &mut v.formation_30,
        ] {
            if !s.trim().is_empty() {
                *s = parse_date(s.trim())?.to_string();
            } else {
                s.clear();
            }
        }
        for p in &mut v.periodes {
            p.debut = parse_date(&p.debut)?.to_string();
            p.fin = parse_date(&p.fin)?.to_string();
            p.employeur = p.employeur.trim().into();
        }
        if v.reduction.is_empty() {
            v.reduction = "0".into();
        }
        Ok(v)
    }
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Period {
    pub employeur: String,
    pub debut: Date,
    pub fin: Date,
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Retained {
    pub periode: Period,
    pub debut_retenu: Date,
    pub fin_retenue: Date,
    pub mois: i32,
    pub automatique: bool,
}
#[derive(Clone, Debug)]
pub struct Dossier {
    pub nom: String,
    pub naissance: Date,
    pub nomination_provisoire: Date,
    pub sous_groupe_id: String,
    pub duree_service: i32,
    pub reduction: i32,
    pub periodes: Vec<Period>,
    pub examen: Option<Date>,
    pub examen_non_reussi: bool,
    pub formation_12: Option<Date>,
    pub formation_30: Option<Date>,
    pub examen_2: Option<Date>,
}
impl Dossier {
    pub fn employee(&self) -> bool {
        self.sous_groupe_id.starts_with("E_")
    }
    pub fn teaching(&self) -> bool {
        self.sous_groupe_id.ends_with("_ENSEIGNEMENT")
    }
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Situation {
    pub grade: String,
    pub echelon: usize,
    pub points: i32,
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Event {
    pub date: Date,
    pub ordre: usize,
    pub nature: String,
    pub situation: Situation,
    pub detail: String,
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Career {
    pub carriere_id: String,
    pub sous_groupe_id: String,
    pub nomination_definitive: Date,
    pub debut_fictif: Date,
    pub bonification_mois: i32,
    pub periodes: Vec<Retained>,
    pub computation: Vec<Event>,
    pub carriere: Vec<Event>,
    pub motif_fin: String,
    pub hypotheses: Vec<String>,
}
#[derive(Clone, Debug)]
pub struct Transition {
    pub destination: String,
    pub nature: String,
    pub mois_nomination: Option<i32>,
    pub mois_precedent: Option<i32>,
    pub formation: Option<i32>,
    pub examen: bool,
    pub dispense_age: Option<i32>,
    pub examen_2: bool,
    pub rang_utile: bool,
}
#[derive(Debug, Default, PartialEq, Eq)]
pub struct Requirements {
    pub exam: bool,
    pub second_exam: bool,
    pub training12: bool,
    pub training30: bool,
}
pub struct Ref {
    pub careers: HashMap<String, Row>,
    pub subgroups: Vec<Row>,
    pub grids: HashMap<(String, String), Vec<i32>>,
    pub transitions: HashMap<(String, String), Transition>,
}
impl Ref {
    pub fn new() -> Result<Self> {
        let careers: HashMap<_, _> = rows("carrieres.csv")?
            .into_iter()
            .map(|r| (r["carriere_id"].clone(), r))
            .collect();
        let subgroups = rows("sous_groupes.csv")?;
        type OrderedGrid = Vec<(usize, usize, i32)>;
        let mut ordered: HashMap<(String, String), OrderedGrid> = HashMap::new();
        for r in rows("echelons.csv")? {
            ordered
                .entry((r["carriere_id"].clone(), r["grade"].clone()))
                .or_default()
                .push((
                    r["ordre"].parse()?,
                    r["echelon"].parse()?,
                    r["points_indiciaires"].parse()?,
                ));
        }
        let mut grids = HashMap::new();
        for (k, mut g) in ordered {
            g.sort();
            ensure!(
                g.iter()
                    .enumerate()
                    .all(|(i, x)| x.0 == i + 1 && x.1 == i + 1)
                    && g.windows(2).all(|x| x[0].2 < x[1].2),
                "Grille indiciaire invalide"
            );
            grids.insert(k, g.iter().map(|x| x.2).collect());
        }
        let mut transitions = HashMap::new();
        for r in rows("avancements.csv")? {
            let n = |s: &str| -> Result<Option<i32>> {
                if r[s].is_empty() {
                    Ok(None)
                } else {
                    Ok(Some(r[s].parse()?))
                }
            };
            let k = (r["carriere_id"].clone(), r["grade_origine"].clone());
            let t = Transition {
                destination: r["grade_destination"].clone(),
                nature: r["regle_id"].clone(),
                mois_nomination: n("mois_depuis_nomination")?,
                mois_precedent: n("mois_depuis_avancement_precedent")?,
                formation: n("jours_formation_min")?,
                examen: r["examen_promotion_requis"] == "1",
                dispense_age: n("age_dispense_examen_dernier_avancement")?,
                examen_2: r["deuxieme_examen_requis"] == "1",
                rang_utile: r["rang_utile_requis"] == "1",
            };
            ensure!(
                grids.contains_key(&k)
                    && grids.contains_key(&(k.0.clone(), t.destination.clone()))
                    && !transitions.contains_key(&k),
                "Transition invalide"
            );
            transitions.insert(k, t);
        }
        let rf = Self {
            careers,
            subgroups,
            grids,
            transitions,
        };
        for c in rf.careers.keys() {
            let g = rf.grades(c)?;
            ensure!(g.len() >= 3, "Carrière incomplète");
            let expected = rows("grades.csv")?
                .iter()
                .filter(|r| &r["carriere_id"] == c)
                .count();
            ensure!(expected == g.len(), "Grades incohérents");
        }
        Ok(rf)
    }
    pub fn subgroup(&self, id: &str) -> Result<&Row> {
        self.subgroups
            .iter()
            .find(|r| r["sous_groupe_id"] == id)
            .ok_or_else(|| anyhow!("Sous-groupe inconnu."))
    }
    pub fn grid(&self, c: &str, g: &str) -> &Vec<i32> {
        &self.grids[&(c.into(), g.into())]
    }
    pub fn situation(&self, c: &str, g: &str, e: usize) -> Result<Situation> {
        let p = self
            .grid(c, g)
            .get(e.wrapping_sub(1))
            .ok_or_else(|| anyhow!("Échelon inexistant"))?;
        Ok(Situation {
            grade: g.into(),
            echelon: e,
            points: *p,
        })
    }
    pub fn terminal(&self, c: &str, s: &Situation) -> bool {
        s.echelon == self.grid(c, &s.grade).len()
    }
    pub fn next(&self, c: &str, s: &Situation) -> Result<Situation> {
        self.situation(
            c,
            &s.grade,
            (s.echelon + 1).min(self.grid(c, &s.grade).len()),
        )
    }
    pub fn change(&self, c: &str, s: &Situation, dest: &str) -> Result<Situation> {
        let terminal = self.terminal(c, s);
        let threshold = if terminal {
            s.points
        } else {
            self.next(c, s)?.points
        };
        let grid = self.grid(c, dest);
        let i = grid
            .iter()
            .position(|p| *p > threshold)
            .ok_or_else(|| anyhow!("Aucun échelon strictement supérieur."))?;
        self.situation(c, dest, (i + 1 + usize::from(terminal)).min(grid.len()))
    }
    pub fn transition(&self, d: &Dossier, c: &str, g: &str) -> Option<Transition> {
        let t = self.transitions.get(&(c.into(), g.into()))?;
        Some(Self::for_subgroup(t.clone(), &d.sous_groupe_id))
    }
    fn for_subgroup(mut t: Transition, subgroup: &str) -> Transition {
        if subgroup == "A1_ENSEIGNEMENT" && t.nature == "PROMOTION_SUPERIEUR" {
            t.nature = "AVANCEMENT_GENERAL".into();
            t.mois_precedent = Some(12);
        }
        if subgroup.starts_with("E_") && subgroup.ends_with("_ENSEIGNEMENT") {
            t.nature = "AVANCEMENT_GENERAL".into();
            t.examen = false;
            t.dispense_age = None;
        }
        t
    }
    pub fn grades(&self, c: &str) -> Result<Vec<String>> {
        let mut out = vec![self.careers[c]["grade_computation"].clone()];
        while let Some(t) = self
            .transitions
            .get(&(c.into(), out.last().unwrap().clone()))
        {
            ensure!(!out.contains(&t.destination), "Cycle de transitions");
            out.push(t.destination.clone());
        }
        Ok(out)
    }
    pub fn requirements(&self, subgroup: &str) -> Requirements {
        let mut fields = Requirements::default();
        if let Ok(sg) = self.subgroup(subgroup) {
            for ((career, _), t) in &self.transitions {
                if career == &sg["carriere_id"] {
                    let t = Self::for_subgroup(t.clone(), subgroup);
                    fields.exam |= t.examen;
                    fields.second_exam |= t.examen_2 || t.rang_utile;
                    fields.training12 |= t.formation == Some(12);
                    fields.training30 |= t.formation == Some(30);
                }
            }
        }
        fields
    }
    pub fn exam_required(&self, d: &Dossier, c: &str) -> bool {
        self.transitions
            .keys()
            .any(|(cid, g)| cid == c && self.transition(d, c, g).is_some_and(|t| t.examen))
    }
}
fn optional(s: &str) -> Result<Option<Date>> {
    if s.is_empty() {
        Ok(None)
    } else {
        Ok(Some(parse_date(s)?))
    }
}
pub fn validate(input: &Input, rf: &Ref) -> Result<(Input, Dossier)> {
    let mut v = input.canonical()?;
    let p = v.person()?;
    let sg = rf.subgroup(&v.sous_groupe_id)?;
    let employee = v.sous_groupe_id.starts_with("E_");
    ensure!(
        v.statut == if employee { "EMPLOYE" } else { "FONCTIONNAIRE" } && v.groupe == sg["groupe"],
        "Groupe et sous-groupe incompatibles avec le statut."
    );
    let birth = parse_date(&v.naissance)?;
    let entry = parse_date(&v.nomination_provisoire)?;
    ensure!(
        entry > birth && entry.day() == 1,
        "La date d’entrée doit être le premier du mois et postérieure à la naissance."
    );
    let service: i32 = v.duree_service.parse()?;
    ensure!(
        service == 24 || (!employee && service == 36),
        "Durée : 24 ou 36 mois (24 pour les employés)."
    );
    ensure!(
        v.reduction.bytes().all(|b| b.is_ascii_digit()) && v.reduction.len() <= 3,
        "Réduction invalide."
    );
    let reduction: i32 = v.reduction.parse()?;
    ensure!(
        (0..=12).contains(&reduction),
        "La réduction doit être entre 0 et 12 mois."
    );
    let def = add_months(entry, service - reduction)?;
    if employee && v.sous_groupe_id.ends_with("_ENSEIGNEMENT") {
        v.examen.clear();
        v.examen_non_reussi = false;
    }
    let exam = optional(&v.examen)?;
    let exam2 = optional(&v.examen_2)?;
    let f12 = optional(&v.formation_12)?;
    let f30 = optional(&v.formation_30)?;
    for (s, date) in [
        ("Examen", exam),
        ("Deuxième examen", exam2),
        ("Formation 12 jours", f12),
        ("Formation 30 jours", f30),
    ] {
        ensure!(
            date.is_none_or(|x| x > def),
            "{s} : date strictement postérieure au début de carrière."
        );
    }
    ensure!(
        !(v.examen_non_reussi && exam.is_some()),
        "Examen non réussi et date de réussite incompatibles."
    );
    ensure!(
        exam2.is_none() || v.sous_groupe_id == "C2bis_TRANSPORT",
        "Deuxième examen réservé aux agents de transport."
    );
    ensure!(
        !matches!((exam,exam2),(Some(a),Some(b)) if b<=a),
        "Deuxième examen postérieur au premier."
    );
    ensure!(
        !matches!((f12,f30),(Some(a),Some(b)) if b<=a),
        "Formation 30 jours postérieure aux 12 jours."
    );
    ensure!(v.periodes.len() <= 100, "100 périodes au maximum.");
    let mut periods = vec![];
    for (i, p) in v.periodes.iter().enumerate() {
        ensure!(text_valid(&p.employeur, 200), "Employeur invalide.");
        let a = parse_date(&p.debut)?;
        let b = parse_date(&p.fin)?;
        ensure!(
            a > birth && a < entry && b <= entry && b >= a,
            "Période {} : dates invalides.",
            i + 1
        );
        periods.push(Period {
            employeur: if p.employeur.is_empty() {
                format!("Période {}", i + 1)
            } else {
                p.employeur.clone()
            },
            debut: a,
            fin: b,
        });
    }
    periods.sort_by_key(|x| (x.debut, x.fin));
    let mut end = None;
    for p in &periods {
        if p.debut < p.fin {
            ensure!(
                end.is_none_or(|x| p.debut >= x),
                "Chevauchement des périodes."
            );
            end = Some(p.fin);
        }
    }
    let d = Dossier {
        nom: format!("{} {}", p.prenom, p.nom),
        naissance: birth,
        nomination_provisoire: entry,
        sous_groupe_id: v.sous_groupe_id.clone(),
        duree_service: service,
        reduction,
        periodes: periods,
        examen: exam,
        examen_non_reussi: v.examen_non_reussi,
        formation_12: f12,
        formation_30: f30,
        examen_2: exam2,
    };
    Ok((v, d))
}
fn push(events: &mut Vec<Event>, date: Date, nature: &str, s: &Situation, detail: &str) {
    let ordre = events
        .last()
        .filter(|e| e.date == date)
        .map_or(1, |e| e.ordre + 1);
    events.push(Event {
        date,
        ordre,
        nature: nature.into(),
        situation: s.clone(),
        detail: detail.into(),
    })
}
fn exam_assumed(d: &Dossier) -> &'static str {
    if d.employee() {
        "Examen de carrière supposé réussi"
    } else {
        "Examen de promotion supposé réussi"
    }
}
fn transition_date(
    t: &Transition,
    d: &Dossier,
    def: Date,
    prev: Date,
    dispensed: bool,
) -> Result<(Option<Date>, String)> {
    let mut base = def.max(prev);
    if let Some(n) = t.mois_nomination {
        base = base.max(add_months(def, n)?);
    }
    if let Some(n) = t.mois_precedent {
        base = base.max(add_months(prev, n)?);
    }
    let mut notes = vec![];
    let exam = d.examen.map(report).transpose()?;
    if let Some(a) = t.dispense_age {
        let mut dispense = add_months(report(d.naissance)?, a * 12)?;
        if d.employee() {
            dispense = dispense.max(add_months(def, 96)?);
        }
        if d.examen_non_reussi || exam.is_some_and(|e| base.max(dispense) < base.max(e)) {
            base = base.max(dispense);
            notes.push("Dispense examen à 50 ans".into());
        } else if let Some(e) = exam {
            base = base.max(e);
        } else {
            notes.push(exam_assumed(d).into());
        }
    } else if t.examen || dispensed {
        if d.examen_non_reussi {
            return Ok((None, "EXAMEN_PROMOTION_NON_REUSSI".into()));
        }
        if let Some(e) = exam {
            base = base.max(e);
        } else {
            notes.push(exam_assumed(d).into());
        }
    }
    if let Some(n) = t.formation {
        let f = if n == 12 {
            d.formation_12
        } else {
            d.formation_30
        };
        if let Some(f) = f {
            base = base.max(report(f)?);
        } else {
            notes.push(if n == 12 && management(&d.sous_groupe_id) {
                "12 jours cycle de formation en management public supposés accomplis".into()
            } else {
                format!("{n} jours de formation continue supposés accomplis")
            });
        }
    }
    if t.examen_2 || t.rang_utile {
        let Some(e) = d.examen_2 else {
            return Ok((None, "DEUXIEME_EXAMEN_NON_REUSSI".into()));
        };
        base = base.max(report(e)?);
        if t.rang_utile {
            notes.push("Rang utile supposé satisfait".into());
        }
    }
    Ok((Some(base), notes.join("; ")))
}
fn next_date(rf: &Ref, c: &str, s: &Situation, d: Date, n: i32) -> Result<Option<Date>> {
    if rf.terminal(c, s) {
        Ok(None)
    } else {
        Ok(Some(add_months(d, n)?))
    }
}
pub fn calculate(d: &Dossier, rf: &Ref) -> Result<Career> {
    let c = rf.subgroup(&d.sous_groupe_id)?["carriere_id"].clone();
    let params = &rf.careers[&c];
    let def = add_months(d.nomination_provisoire, d.duree_service - d.reduction)?;
    let mut periods = d.periodes.clone();
    periods.push(Period {
        employeur: if d.employee() {
            "Période d’initiation"
        } else {
            "Service provisoire"
        }
        .into(),
        debut: d.nomination_provisoire,
        fin: def,
    });
    let n = periods.len();
    let retained: Vec<_> = periods
        .into_iter()
        .enumerate()
        .map(|(i, p)| {
            Ok(Retained {
                debut_retenu: report(p.debut)?,
                fin_retenue: report(p.fin)?,
                mois: duration(p.debut, p.fin)?,
                periode: p,
                automatique: i + 1 == n,
            })
        })
        .collect::<Result<_>>()?;
    let total: i32 = retained.iter().map(|p| p.mois).sum();
    let fict = add_months(def, -total)?;
    let grade = &params["grade_computation"];
    let mut s = rf.situation(
        &c,
        grade,
        params["echelon_base_traitement_initial"].parse()?,
    )?;
    let mut computation = vec![];
    let mut career = vec![];
    push(&mut computation, fict, "DEBUT_FICTIF", &s, "");
    let mut next = next_date(rf, &c, &s, fict, 12)?;
    while let Some(day) = next.filter(|day| *day < def) {
        s = rf.next(&c, &s)?;
        push(&mut computation, day, "ECHELON_FICTIF", &s, "");
        next = next_date(rf, &c, &s, day, 24)?;
    }
    let provisional = rf.situation(&c, grade, params["echelon_service_provisoire"].parse()?)?;
    push(
        &mut career,
        d.nomination_provisoire,
        "NOMINATION_PROVISOIRE",
        &provisional,
        "",
    );
    if d.employee() && def > add_months(d.nomination_provisoire, 12)? {
        push(
            &mut career,
            add_months(d.nomination_provisoire, 12)?,
            "INITIATION_DEUXIEME_ANNEE",
            &rf.situation(&c, grade, 4)?,
            "",
        );
    }
    push(&mut career, def, "NOMINATION_DEFINITIVE", &s, "");
    if next == Some(def) {
        s = rf.next(&c, &s)?;
        push(&mut career, def, "AVANCEMENT_ECHELON", &s, "");
        next = next_date(rf, &c, &s, def, 24)?;
    }
    let mut prev = def;
    let mut dispensed = false;
    let mut hypotheses = vec![];
    let motif = loop {
        let t = rf.transition(d, &c, &s.grade);
        let (gd, detail) = if let Some(t) = &t {
            transition_date(t, d, def, prev, dispensed)?
        } else {
            (None, String::new())
        };
        if next.is_none() && gd.is_none() {
            break if t.is_some() {
                detail
            } else {
                "PLAFOND_CARRIERE".into()
            };
        }
        if let Some(day) = next.filter(|day| gd.is_none_or(|x| *day < x)) {
            s = rf.next(&c, &s)?;
            push(&mut career, day, "AVANCEMENT_ECHELON", &s, "");
            next = next_date(rf, &c, &s, day, 24)?;
            continue;
        }
        let day = gd.unwrap();
        let t = t.unwrap();
        let nature = if t.nature == "AVANCEMENT_GENERAL" {
            "AVANCEMENT_GRADE"
        } else {
            "PROMOTION"
        };
        for note in detail.split("; ").filter(|x| x.contains("supposé")) {
            if !hypotheses.iter().any(|h| h == note) {
                hypotheses.push(note.to_string());
            }
        }
        if detail.contains("Dispense examen") {
            dispensed = true;
        }
        if next == Some(day) {
            let a1 = rf.change(&c, &s, &t.destination)?;
            let a2 = rf.next(&c, &a1)?;
            let b1 = rf.next(&c, &s)?;
            let b2 = rf.change(&c, &b1, &t.destination)?;
            if a2.echelon >= b2.echelon {
                push(&mut career, day, nature, &a1, &detail);
                push(
                    &mut career,
                    day,
                    "AVANCEMENT_ECHELON",
                    &a2,
                    if a1 == a2 {
                        "Sans effet — dernier échelon atteint"
                    } else {
                        ""
                    },
                );
                s = a2;
            } else {
                push(&mut career, day, "AVANCEMENT_ECHELON", &b1, "");
                push(&mut career, day, nature, &b2, &detail);
                s = b2;
            }
            next = next_date(rf, &c, &s, day, 24)?;
        } else {
            s = rf.change(&c, &s, &t.destination)?;
            push(&mut career, day, nature, &s, &detail);
            if rf.terminal(&c, &s) {
                next = None;
            } else if next.is_none() {
                next = Some(add_months(day, 24)?);
            }
        }
        prev = day;
    };
    Ok(Career {
        carriere_id: c,
        sous_groupe_id: d.sous_groupe_id.clone(),
        nomination_definitive: def,
        debut_fictif: fict,
        bonification_mois: total,
        periodes: retained,
        computation,
        carriere: career,
        motif_fin: motif,
        hypotheses,
    })
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Treatment {
    pub evenement: Event,
    pub prime: i32,
}
pub fn supplement(d: &Dossier, r: &Career, rf: &Ref) -> Result<(Vec<Treatment>, Vec<String>)> {
    let c = &r.carriere_id;
    let grades = rf.grades(c)?;
    let age = add_months(first(d.naissance), 661)?;
    let twelve = add_months(r.nomination_definitive, 144)?;
    let twenty = if d.employee() {
        Some(add_months(r.nomination_definitive, 240)?)
    } else {
        None
    };
    let exam = d.examen.map(report).transpose()?;
    let formation = d.formation_12.map(report).transpose()?;
    let extension = Date::from_ymd_opt(2022, 5, 1).unwrap();
    let required = rf.exam_required(d, c);
    let mut hypotheses = BTreeSet::new();
    let mut amount = |s: &Situation, day: Date| -> i32 {
        if day < age
            || day < r.nomination_definitive
            || (required && (d.examen_non_reussi || exam.is_some_and(|e| day < e)))
        {
            return 0;
        }
        let target = if d.employee() {
            if day < twenty.unwrap() || &s.grade != grades.last().unwrap() {
                return 0;
            }
            grades.last().unwrap().as_str()
        } else if c == "C2bis_TRANSPORT" && s.grade == "7" {
            if day < twelve.max(extension) || formation.is_some_and(|e| day < e) {
                return 0;
            }
            if formation.is_none() {
                hypotheses.insert("Supplément 55 ans — 12 jours de formation continue supposés accomplis pour l'agent de transport.".to_string());
            }
            "7bis"
        } else if s.grade == grades[grades.len() - 3] {
            &grades[grades.len() - 2]
        } else if grades[grades.len() - 2..].contains(&s.grade) {
            grades.last().unwrap()
        } else {
            return 0;
        };
        let pts = (*rf.grid(c, target).last().unwrap() - s.points).max(0);
        if pts > 0 && required && exam.is_none() {
            hypotheses.insert(format!(
                "Supplément 55 ans — {}.",
                if d.employee() {
                    "examen de carrière supposé réussi"
                } else {
                    "examen de promotion supposé réussi"
                }
            ));
        }
        pts
    };
    let mut lines: Vec<_> = r
        .computation
        .iter()
        .cloned()
        .map(|evenement| Treatment {
            evenement,
            prime: 0,
        })
        .collect();
    let mut events: BTreeMap<Date, Vec<&Event>> = BTreeMap::new();
    for e in &r.carriere {
        if !matches!(
            e.nature.as_str(),
            "NOMINATION_PROVISOIRE" | "INITIATION_DEUXIEME_ANNEE"
        ) {
            events.entry(e.date).or_default().push(e);
        }
    }
    let mut thresholds = BTreeSet::from([age]);
    if let Some(t) = twenty {
        thresholds.insert(t);
    }
    if let Some(e) = exam.filter(|_| required) {
        thresholds.insert(e);
    }
    if c == "C2bis_TRANSPORT" {
        thresholds.extend([twelve, extension]);
        if let Some(f) = formation {
            thresholds.insert(f);
        }
    }
    let dates: BTreeSet<_> = events
        .keys()
        .copied()
        .chain(thresholds.iter().copied())
        .collect();
    let mut s = None;
    let mut prev = 0;
    for day in dates {
        let es = events.get(&day).map(Vec::as_slice).unwrap_or(&[]);
        let condition_day = if thresholds.contains(&day) {
            day.pred_opt().unwrap_or(day)
        } else {
            day
        };
        for &e in es {
            s = Some(e.situation.clone());
            prev = amount(&e.situation, condition_day);
            lines.push(Treatment {
                evenement: e.clone(),
                prime: prev,
            });
        }
        if let Some(s) = s.as_ref().filter(|_| thresholds.contains(&day)) {
            let new = amount(s, day);
            if new != prev {
                let detail = if new == 0 {
                    "Fin du supplément à 55 ans"
                } else if day == age {
                    "55 ans"
                } else if Some(day) == twenty {
                    "20 ans de service — supplément à 55 ans"
                } else {
                    "Conditions du supplément remplies"
                };
                lines.push(Treatment {
                    evenement: Event {
                        date: day,
                        ordre: es.last().map_or(1, |e| e.ordre + 1),
                        nature: "SUPPLEMENT_55_ANS".into(),
                        situation: s.clone(),
                        detail: detail.into(),
                    },
                    prime: new,
                });
                prev = new;
            }
        }
    }
    Ok((lines, hypotheses.into_iter().collect()))
}
