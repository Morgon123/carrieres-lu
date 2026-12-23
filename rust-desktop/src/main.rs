#![cfg_attr(all(windows, not(debug_assertions)), windows_subsystem = "windows")]
mod native_dialog;
mod security;
#[cfg(windows)]
mod windows_security;
use anyhow::{anyhow, ensure, Context, Result};
use carrieres_lu_rust::{
    database::{Archive, Db, DuplicateMatricule, Revision},
    engine::*,
    exports,
    links::{self, LegalLinks},
    presentation::{self, Fiche},
    vault::Vault,
};
use rfd::{FileDialog, MessageDialog};
use slint::{ComponentHandle, Model, ModelRc, SharedString, VecModel};
use std::{
    cell::RefCell,
    path::{Path, PathBuf},
    rc::Rc,
};
slint::include_modules!();
fn model<T: Clone + 'static>(v: Vec<T>) -> ModelRc<T> {
    ModelRc::new(VecModel::from(v))
}
fn ss(s: impl AsRef<str>) -> SharedString {
    s.as_ref().into()
}
fn fmt(s: &str) -> String {
    if s.is_empty() {
        String::new()
    } else {
        parse_date(s).map(fr).unwrap_or_else(|_| s.to_string())
    }
}
fn revision_date(timestamp: &str) -> String {
    chrono::DateTime::parse_from_rfc3339(timestamp)
        .map(|dt| {
            dt.with_timezone(&chrono::Local)
                .format("%d-%m-%Y")
                .to_string()
        })
        .unwrap_or_else(|_| "—".into())
}
fn digits_date(s: &str) -> String {
    if s.len() == 8 && s.bytes().all(|c| c.is_ascii_digit()) {
        format!("{}-{}-{}", &s[..2], &s[2..4], &s[4..])
    } else {
        s.to_owned()
    }
}
fn storage_message(e: &anyhow::Error) -> String {
    use rusqlite::ErrorCode;
    use std::io::ErrorKind;
    let sql = e
        .downcast_ref::<rusqlite::Error>()
        .and_then(|e| e.sqlite_error_code());
    let io = e.downcast_ref::<std::io::Error>().map(|e| e.kind());
    match (sql, io) {
        (Some(ErrorCode::DiskFull), _)
        | (_, Some(ErrorKind::StorageFull | ErrorKind::QuotaExceeded)) => {
            "Espace disque insuffisant. Libérez de l’espace et réessayez.".into()
        }
        (Some(ErrorCode::ReadOnly | ErrorCode::PermissionDenied), _)
        | (_, Some(ErrorKind::PermissionDenied | ErrorKind::ReadOnlyFilesystem)) => {
            "Écriture ou accès refusé. Vérifiez les droits sur le fichier et son dossier.".into()
        }
        (Some(ErrorCode::CannotOpen | ErrorCode::SystemIoFailure), _) => {
            "Base inaccessible. Vérifiez le disque et les droits d’accès.".into()
        }
        (Some(ErrorCode::DatabaseBusy | ErrorCode::DatabaseLocked), _) => {
            "La base est occupée. Fermez toute autre instance et réessayez.".into()
        }
        (Some(ErrorCode::DatabaseCorrupt | ErrorCode::NotADatabase), _) => {
            "Base illisible ou endommagée. Conservez le coffre et vérifiez votre sauvegarde.".into()
        }
        (_, Some(ErrorKind::UnexpectedEof)) => {
            "Fichier incomplet. Vérifiez la copie et réessayez.".into()
        }
        _ => e.to_string(),
    }
}
fn error(ui: &App, e: anyhow::Error) {
    let message = ss(storage_message(&e));
    if ui.get_dialog_mode().is_empty() {
        ui.set_error_message(message);
    } else {
        ui.set_dialog_error(message);
    }
}
fn status(ui: &App, s: &str) {
    ui.set_status_message(ss(s));
    ui.set_error_message("".into());
}
fn string(v: &serde_json::Value) -> String {
    v.as_str()
        .map(str::to_owned)
        .unwrap_or_else(|| v.to_string())
}
fn table_row(l: &[String], strong: bool) -> TableRow {
    let get = |i: usize| ss(l.get(i).map(String::as_str).unwrap_or(""));
    TableRow {
        a: get(0),
        b: get(1),
        c: get(2),
        d: get(3),
        e: get(4),
        f: get(5),
        g: get(6),
        strong,
    }
}
fn period_row(p: &PeriodInput) -> PeriodRow {
    PeriodRow {
        employer: ss(&p.employeur),
        start_date: ss(&p.debut),
        end_date: ss(&p.fin),
    }
}
fn conditions_rows(f: &Fiche, links: &LegalLinks) -> Vec<ConditionRow> {
    let mut out = vec![];
    let mut add = |t: &str, u: &str, head: bool, muted: bool| {
        out.push(ConditionRow {
            text: ss(t),
            url: ss(links.resolve(u).unwrap_or_default()),
            heading: head,
            muted,
        })
    };
    add("Conditions et hypothèses", "", true, false);
    if let Some(c) = &f.conditions_structure {
        for x in &c.hypotheses {
            add(&format!("• {x}"), "", false, false);
        }
        for x in &c.notes {
            add(x, "", false, true);
        }
        add("Bases légales", "", true, false);
        add(&c.introduction, "", false, true);
        for r in &c.rubriques {
            add(&r.titre, "", true, false);
            for x in &r.references {
                add(&x.libelle, &x.url, false, false);
            }
            if !r.note.is_empty() {
                add(&r.note, "", false, true);
            }
        }
    } else {
        for line in f.conditions.lines() {
            if let Some((l, u)) = line
                .rsplit_once(" — ")
                .filter(|(_, u)| presentation::legal_url(u))
            {
                add(l, u, false, false);
            } else {
                add(line, "", line == "Bases légales", false);
            }
        }
    }
    out
}
fn display(ui: &App, f: &Fiche, links: &LegalLinks) {
    ui.set_resume(ss(&f.resume));
    ui.set_retained(model(
        f.retenues
            .iter()
            .map(|l| table_row(&l.iter().map(string).collect::<Vec<_>>(), false))
            .collect(),
    ));
    ui.set_results(model(
        presentation::career_lines(f)
            .map(|l| table_row(&l, l.first().is_some_and(|s| !s.is_empty())))
            .collect(),
    ));
    ui.set_conditions(model(conditions_rows(f, links)));
    ui.set_can_export(true);
}
fn clear_result(ui: &App) {
    ui.set_resume(ss("Calcul à effectuer ou à renouveler."));
    ui.set_retained(model(vec![]));
    ui.set_results(model(vec![]));
    ui.set_conditions(model(vec![]));
    ui.set_can_save(false);
    ui.set_can_export(false);
}
// Validation is field-addressed, not a list of unrelated errors in the footer.
// Required fields are highlighted on submission; an empty optional date is valid.
fn checked_date(s: &str, required: bool, error: &mut SharedString) -> Option<Date> {
    if s.is_empty() {
        if required {
            *error = ss("Date obligatoire.");
        }
        return None;
    }
    match parse_date(s) {
        Ok(d) => Some(d),
        Err(_) => {
            *error = ss("Date complète et valide requise (JJ-MM-AAAA).");
            None
        }
    }
}
fn form_validation(v: &Input, career: bool, rf: &Ref) -> (FormErrors, Vec<PeriodError>) {
    use chrono::Datelike;
    let mut e = FormErrors::default();
    if v.matricule.len() != 13 || !v.matricule.bytes().all(|c| c.is_ascii_digit()) {
        e.matricule = ss("Saisissez les 13 chiffres du matricule.");
    }
    let (surname, firstname) = (v.nom.trim(), v.prenom.trim());
    for (name, error) in [(surname, &mut e.surname), (firstname, &mut e.firstname)] {
        if name.is_empty() {
            *error = ss("Champ obligatoire.");
        } else if !text_valid(name, 100) {
            *error = ss("100 caractères maximum, sans caractères de contrôle.");
        }
    }
    if e.surname.is_empty()
        && e.firstname.is_empty()
        && surname.chars().count() + firstname.chars().count() > 199
    {
        e.firstname = ss("Nom et prénom limités à 199 caractères au total.");
    }
    let birth = checked_date(&v.naissance, true, &mut e.birth);
    if birth.is_some_and(|b| add_months(first(b), 661).is_err()) {
        e.birth = ss("Le calcul des 55 ans dépasse la limite des dates.");
    }
    if !career {
        return (e, vec![]);
    }
    let employee = v.statut == "EMPLOYE";
    if v.groupe.is_empty() {
        e.group_error = ss("Sélectionnez un groupe.");
    }
    if !rf
        .subgroup(&v.sous_groupe_id)
        .is_ok_and(|sg| sg["groupe"] == v.groupe && v.sous_groupe_id.starts_with("E_") == employee)
    {
        e.subgroup_error = ss("Sélectionnez un sous-groupe.");
    }
    if v.duree_service != "24" && (employee || v.duree_service != "36") {
        e.duration = ss("Durée non valable pour ce statut.");
    }
    let entry = checked_date(v.nomination_provisoire.trim(), true, &mut e.entry);
    let exam = checked_date(v.examen.trim(), false, &mut e.exam);
    let exam2 = checked_date(v.examen_2.trim(), false, &mut e.exam2);
    let training12 = checked_date(v.formation_12.trim(), false, &mut e.training12);
    let training30 = checked_date(v.formation_30.trim(), false, &mut e.training30);
    if let Some(d) = entry {
        if d.day() != 1 {
            e.entry = ss("La date doit être le premier du mois.");
        } else if birth.is_some_and(|b| d <= b) {
            e.entry = ss("Date strictement postérieure à la naissance.");
        }
    }
    let reduction = if v.reduction.is_empty() {
        Some(0)
    } else {
        v.reduction.parse::<i32>().ok().filter(|n| {
            (0..=12).contains(n)
                && v.reduction.len() <= 3
                && v.reduction.bytes().all(|b| b.is_ascii_digit())
        })
    };
    if reduction.is_none() {
        e.reduction = ss("Un entier de 0 à 12 mois est requis.");
    }
    if let (Some(entry), Some(reduction)) = (entry, reduction) {
        if e.entry.is_empty() {
            match add_months(
                entry,
                v.duree_service.parse::<i32>().unwrap_or(24) - reduction,
            ) {
                Ok(def) => {
                    for (date, error) in [
                        (exam, &mut e.exam),
                        (exam2, &mut e.exam2),
                        (training12, &mut e.training12),
                        (training30, &mut e.training30),
                    ] {
                        if date.is_some_and(|d| report(d).is_err()) {
                            *error = ss("La date d’effet dépasse la limite des dates.");
                        } else if date.is_some_and(|d| d <= def) {
                            *error = ss("Date strictement postérieure au début de carrière.");
                        }
                    }
                }
                Err(_) => e.entry = ss("Le début de carrière dépasse les limites du calcul."),
            }
        }
    }
    if exam.is_some() && v.examen_non_reussi {
        e.exam = ss("Date incompatible avec un examen non réussi.");
    }
    if exam2.is_some() && v.sous_groupe_id != "C2bis_TRANSPORT" {
        e.exam2 = ss("Deuxième examen réservé aux agents de transport.");
    } else if e.exam2.is_empty() && matches!((exam,exam2),(Some(a),Some(b)) if b<=a) {
        e.exam2 = ss("Date strictement postérieure au premier examen.");
    }
    if e.training30.is_empty() && matches!((training12,training30),(Some(a),Some(b)) if b<=a) {
        e.training30 = ss("Date strictement postérieure aux 12 jours.");
    }
    let mut periods = vec![PeriodError::default(); v.periodes.len()];
    let mut ranges = Vec::with_capacity(periods.len());
    for (i, p) in v.periodes.iter().enumerate() {
        let pe = &mut periods[i];
        if !text_valid(p.employeur.trim(), 200) {
            pe.employer = ss("200 caractères maximum, sans caractères de contrôle.");
        }
        let a = checked_date(&p.debut, true, &mut pe.start);
        let b = checked_date(&p.fin, true, &mut pe.end);
        if a.is_some_and(|x| birth.is_some_and(|y| x <= y)) {
            pe.start = ss("Après la naissance.");
        } else if a.is_some_and(|x| entry.is_some_and(|y| x >= y)) {
            pe.start = ss("Avant la date d’entrée.");
        }
        if b.is_some_and(|x| entry.is_some_and(|y| x > y)) {
            pe.end = ss("Au plus tard à la date d’entrée.");
        } else if matches!((a,b),(Some(a),Some(b)) if b<a) {
            pe.end = ss("Fin antérieure au début.");
        }
        if let (Some(a), Some(b)) = (a, b) {
            if a < b && pe.start.is_empty() && pe.end.is_empty() {
                ranges.push((a, b, i));
            }
        }
    }
    ranges.sort_unstable();
    let mut latest: Option<(Date, usize)> = None;
    for (a, b, i) in ranges {
        if let Some((end, j)) = latest {
            if a < end {
                // Both rows are identified; the later start overlaps the earlier end.
                periods[i].start = ss(format!("Chevauchement : période {}.", j + 1));
                periods[j].end = ss(format!("Chevauchement : période {}.", i + 1));
            }
        }
        if latest.is_none_or(|(end, _)| b > end) {
            latest = Some((b, i));
        }
    }
    (e, periods)
}

// A modal confirmation is a deferred operation, never a native nested event loop.
#[derive(Clone, Debug)]
enum Pending {
    Home,
    New,
    OpenPerson(String),
    LoadRevision {
        matricule: String,
        id: i64,
        tab: i32,
    },
    Close,
    DeleteRevision {
        matricule: String,
        id: i64,
        tab: i32,
    },
    DeletePerson(String),
    Overwrite,
    UseCurrentIdentity,
}
struct State {
    session: Option<Vault>,
    security: security::Security,
    rf: Ref,
    links: LegalLinks,
    links_file: PathBuf,
    links_fallback: bool,
    active: Option<String>,
    revision: Option<i64>,
    revisions: Vec<Revision>,
    periods: Vec<PeriodInput>,
    period_rows: Rc<VecModel<PeriodRow>>,
    period_errors: Rc<VecModel<PeriodError>>,

    group_ids: Vec<String>,
    sub_ids: Vec<String>,
    archive: Option<Archive>,
    fresh: bool,
    dirty: bool,
    pending: Option<Pending>,
}
impl State {
    fn db(&self) -> Result<&Db> {
        Ok(&self.session.as_ref().context("Dossiers verrouillés.")?.db)
    }
    fn new(dir: PathBuf) -> Result<Self> {
        let links_file = dir.with_file_name("bases-legales.json");
        let (links, links_fallback) = match std::fs::read(&links_file) {
            Ok(bytes) => match LegalLinks::from_json(&bytes) {
                Ok(links) => (links, false),
                Err(_) => (LegalLinks::catalogue()?, true),
            },
            Err(err) => (
                LegalLinks::catalogue()?,
                err.kind() != std::io::ErrorKind::NotFound,
            ),
        };
        Ok(Self {
            links,
            links_file,
            links_fallback,
            session: None,
            security: security::Security::new(dir),
            rf: Ref::new()?,
            active: None,
            revision: None,
            revisions: vec![],
            periods: vec![],
            period_rows: Rc::new(VecModel::default()),
            period_errors: Rc::new(VecModel::default()),

            group_ids: vec![],
            sub_ids: vec![],
            archive: None,
            fresh: false,
            dirty: false,
            pending: None,
        })
    }
    fn input(&self, ui: &App) -> Input {
        let s = |x: SharedString| x.to_string();
        let subgroup = self
            .sub_ids
            .get(ui.get_subgroup_index().max(0) as usize)
            .cloned()
            .unwrap_or_default();
        Input {
            statut: if ui.get_status_index() == 1 {
                "EMPLOYE"
            } else {
                "FONCTIONNAIRE"
            }
            .into(),
            matricule: s(ui.get_matricule()),
            nom: s(ui.get_surname()),
            prenom: s(ui.get_firstname()),
            naissance: s(ui.get_birth()),
            nomination_provisoire: s(ui.get_entry_date()),
            groupe: self
                .group_ids
                .get(ui.get_group_index().max(0) as usize)
                .cloned()
                .unwrap_or_default(),
            sous_groupe_id: subgroup,
            duree_service: if ui.get_status_index() == 0 && ui.get_duration_index() == 1 {
                "36"
            } else {
                "24"
            }
            .into(),
            reduction: s(ui.get_reduction()),
            examen: s(ui.get_exam()),
            examen_non_reussi: ui.get_exam_failed(),
            examen_2: s(ui.get_exam2()),
            formation_12: s(ui.get_training12()),
            formation_30: s(ui.get_training30()),
            periodes: self.periods.clone(),
        }
    }
    fn set_groups(&mut self, ui: &App, selected: &str) {
        let employee = ui.get_status_index() == 1;
        let mut groups = vec![String::new()];
        for sg in &self.rf.subgroups {
            if sg["sous_groupe_id"].starts_with("E_") == employee && !groups.contains(&sg["groupe"])
            {
                groups.push(sg["groupe"].clone());
            }
        }
        let index = groups.iter().position(|g| g == selected).unwrap_or(0);
        ui.set_groups(model(
            groups
                .iter()
                .map(|g| ss(if g.is_empty() { "Sélectionner" } else { g }))
                .collect(),
        ));
        self.group_ids = groups;
        ui.set_group_index(index as i32);
    }
    fn set_subgroups(&mut self, ui: &App, selected: &str) {
        let employee = ui.get_status_index() == 1;
        let group = self
            .group_ids
            .get(ui.get_group_index().max(0) as usize)
            .cloned()
            .unwrap_or_default();
        let mut ids = vec![String::new()];
        let mut names = vec![ss("Sélectionner")];
        for sg in &self.rf.subgroups {
            if sg["sous_groupe_id"].starts_with("E_") == employee && sg["groupe"] == group {
                ids.push(sg["sous_groupe_id"].clone());
                names.push(ss(&sg["libelle"]));
            }
        }
        let index = ids.iter().position(|x| x == selected).unwrap_or(0);
        self.sub_ids = ids;
        ui.set_subgroups(model(names));
        ui.set_subgroup_index(index as i32);
        self.sub_flags(ui);
    }
    fn sub_flags(&self, ui: &App) {
        let id = self
            .sub_ids
            .get(ui.get_subgroup_index().max(0) as usize)
            .map(String::as_str)
            .unwrap_or("");
        let fields = self.rf.requirements(id);
        ui.set_needs_exam(fields.exam);
        ui.set_transport(fields.second_exam);
        ui.set_needs_training12(fields.training12);
        ui.set_needs_training30(fields.training30);
        ui.set_management(management(id));
        if !fields.exam {
            ui.set_exam("".into());
            ui.set_exam_failed(false);
        }
        if !fields.second_exam {
            ui.set_exam2("".into());
        }
        if !fields.training12 {
            ui.set_training12("".into());
        }
        if !fields.training30 {
            ui.set_training30("".into());
        }
    }
    fn set_periods(&mut self, ui: &App) {
        self.period_errors = Rc::new(VecModel::from(vec![
            PeriodError::default();
            self.periods.len()
        ]));
        ui.set_period_errors(ModelRc::from(self.period_errors.clone()));
        self.period_rows = Rc::new(VecModel::from(
            self.periods.iter().map(period_row).collect::<Vec<_>>(),
        ));
        ui.set_periods(ModelRc::from(self.period_rows.clone()));
    }
    fn set_input(&mut self, ui: &App, v: &Input) {
        ui.set_form_errors(FormErrors::default());
        ui.set_matricule(ss(&v.matricule));
        ui.set_surname(ss(&v.nom));
        ui.set_firstname(ss(&v.prenom));
        ui.set_birth(ss(fmt(&v.naissance)));
        ui.set_status_index(if v.statut == "EMPLOYE" { 1 } else { 0 });
        self.set_groups(ui, &v.groupe);
        ui.set_duration_index(if v.duree_service == "36" { 1 } else { 0 });
        ui.set_reduction(ss(&v.reduction));
        ui.set_entry_date(ss(fmt(&v.nomination_provisoire)));
        ui.set_exam(ss(fmt(&v.examen)));
        ui.set_exam_failed(v.examen_non_reussi);
        ui.set_exam2(ss(fmt(&v.examen_2)));
        ui.set_training12(ss(fmt(&v.formation_12)));
        ui.set_training30(ss(fmt(&v.formation_30)));
        self.set_subgroups(ui, &v.sous_groupe_id);
        self.periods = v
            .periodes
            .iter()
            .map(|p| PeriodInput {
                employeur: p.employeur.clone(),
                debut: fmt(&p.debut),
                fin: fmt(&p.fin),
            })
            .collect();
        self.set_periods(ui);
        self.preview(ui);
    }
    fn preview(&self, ui: &App) {
        let employee = ui.get_status_index() == 1;
        let label = if employee {
            "Période d’initiation"
        } else {
            "Service provisoire"
        };
        let calc = (|| -> Result<String> {
            let e = parse_date(ui.get_entry_date().as_str())?;
            let reduction_text = ui.get_reduction();
            let reduction = if reduction_text.is_empty() {
                0
            } else {
                reduction_text.parse::<i32>()?
            };
            ensure!((0..=12).contains(&reduction), "Réduction invalide");
            let normal = if !employee && ui.get_duration_index() == 1 {
                36
            } else {
                24
            };
            let n = normal - reduction;
            let end = add_months(e, n)?;
            Ok(format!(
                "{label} (automatique)  |  Début : {}  |  Fin : {}  |  {} a. {} m.",
                fr(e),
                fr(end),
                n / 12,
                n % 12
            ))
        })();
        let preview = ss(calc.unwrap_or_else(|_| format!("{label} (automatique)  |  —")));
        if ui.get_auto_preview() != preview {
            ui.set_auto_preview(preview);
        }
    }
    fn refresh_active(&self, ui: &App) {
        ui.set_saved_person(self.active.is_some());
        ui.set_has_revision(self.revision.is_some());
        let text = if let Some(m) = &self.active {
            format!(
                "{} {} — {m}{}",
                ui.get_surname(),
                ui.get_firstname(),
                if self.dirty {
                    "  •  Modifications en cours"
                } else {
                    ""
                }
            )
        } else {
            "Nouveau dossier".into()
        };
        ui.set_active(ss(text));
    }
    fn refresh_revisions(&mut self, ui: &App) -> Result<()> {
        self.revisions = if let Some(m) = &self.active {
            self.db()?.revisions(m)?
        } else {
            vec![]
        };
        self.display_revisions(ui);
        Ok(())
    }
    fn display_revisions(&self, ui: &App) {
        let index = self
            .revisions
            .iter()
            .position(|x| Some(x.id) == self.revision);
        let labels = if self.revisions.is_empty() {
            vec![ss(if self.active.is_some() {
                "Aucune carrière enregistrée"
            } else {
                "Aucune révision"
            })]
        } else {
            self.revisions
                .iter()
                .map(|r| {
                    let statut = match r.statut.as_str() {
                        "EMPLOYE" => "EC",
                        "FONCTIONNAIRE" => "FON",
                        other => other,
                    };
                    let description = if r.description.is_empty() {
                        String::new()
                    } else {
                        format!(" — {}", r.description)
                    };
                    ss(format!(
                        "R{} · {} - {} · {}{}",
                        r.numero,
                        statut,
                        r.groupe,
                        revision_date(&r.modifie_utc),
                        description
                    ))
                })
                .collect()
        };
        ui.set_revisions(model(labels));
        ui.set_revision_index(index.unwrap_or(0) as i32);
        ui.set_revision_dates(ss(index
            .map(|i| {
                format!(
                    "Créée : {}  |  Modifiée : {}",
                    revision_date(&self.revisions[i].cree_utc),
                    revision_date(&self.revisions[i].modifie_utc)
                )
            })
            .unwrap_or_default()));
        self.refresh_active(ui);
    }
    fn search(&self, ui: &App) -> Result<()> {
        // The list is refreshed on entry to the tab, not on unrelated saves or startup.
        if self.session.is_none() || ui.get_tab() != 3 || !ui.get_page().is_empty() {
            return Ok(());
        }
        let people = self.db()?.search(
            ui.get_search_m().as_str(),
            ui.get_search_n().as_str(),
            ui.get_search_p().as_str(),
        )?;
        ui.set_people(model(
            people
                .into_iter()
                .map(|p| PersonRow {
                    matricule: ss(&p.person.matricule),
                    name: ss(&p.person.nom),
                    first: ss(&p.person.prenom),
                    birth: ss(fmt(&p.person.naissance)),
                    count: ss(p.count.to_string()),
                })
                .collect(),
        ));
        Ok(())
    }
    fn reveal_errors(ui: &App, period: Option<usize>) {
        ui.set_tab(0);
        ui.set_status_message("".into());
        ui.set_first_invalid_period(period.map_or(-1, |i| i as i32));
        ui.set_validation_request(ui.get_validation_request().wrapping_add(1));
    }
    fn validate_submission(&self, ui: &App, v: &Input, career: bool) -> bool {
        let (fields, periods) = form_validation(v, career, &self.rf);
        let first = periods.iter().position(|p| *p != PeriodError::default());
        let valid = fields == FormErrors::default() && first.is_none();
        ui.set_error_message("".into());
        ui.set_form_errors(fields);
        for (i, error) in periods.into_iter().enumerate() {
            if self.period_errors.row_data(i).as_ref() != Some(&error) {
                self.period_errors.set_row_data(i, error);
            }
        }
        if !valid {
            Self::reveal_errors(ui, first);
        }
        valid
    }
    fn changed(&mut self, ui: &App, field: &str) {
        // Dismiss stale feedback without checking incomplete input.
        let mut e = ui.get_form_errors();
        if e != FormErrors::default() {
            match field {
                "matricule" => e.matricule = ss(""),
                "surname" => e.surname = ss(""),
                "firstname" => e.firstname = ss(""),
                "birth" => e.birth = ss(""),
                "group" | "status" | "subgroup" => {
                    if field != "subgroup" {
                        e.group_error = ss("");
                    }
                    e.subgroup_error = ss("");
                    e.exam = ss("");
                    e.exam2 = ss("");
                    e.training12 = ss("");
                    e.training30 = ss("");
                }
                "entry" => e.entry = ss(""),
                "duration" => e.duration = ss(""),
                "reduction" => e.reduction = ss(""),
                "exam" => e.exam = ss(""),
                "exam2" => e.exam2 = ss(""),
                "training12" => e.training12 = ss(""),
                "training30" => e.training30 = ss(""),
                _ => {}
            }
            ui.set_form_errors(e);
        }
        // Invalidate a result only once instead of recreating three empty UI
        // models and rebuilding the active-dossier label on every keystroke.
        if self.archive.take().is_some() {
            clear_result(ui);
        }
        self.fresh = false;
        if !self.dirty {
            self.dirty = true;
            self.refresh_active(ui);
        }
        if matches!(field, "entry" | "duration" | "reduction" | "status") {
            self.preview(ui);
        }
    }
    fn show_dialog(&mut self, ui: &App, mode: &str) {
        let was_closed = ui.get_dialog_mode().is_empty();
        ui.set_dialog_error("".into());
        ui.set_dialog_mode(ss(mode));
        if was_closed {
            ui.invoke_show_modal();
        }
    }
    fn close_dialog(&mut self, ui: &App) {
        self.pending = None;
        if !ui.get_dialog_mode().is_empty() {
            ui.set_dialog_mode("".into());
            ui.invoke_close_modal();
        }
        ui.set_dialog_error("".into());
    }
    fn ask(&mut self, ui: &App, pending: Pending, title: &str, message: &str, label: &str) {
        self.pending = Some(pending);
        ui.set_dialog_title(ss(title));
        ui.set_dialog_message(ss(message));
        ui.set_dialog_confirm_label(ss(label));
        self.show_dialog(ui, "confirm");
    }
    fn request_navigation(&mut self, ui: &App, pending: Pending) -> Result<()> {
        // A selected ComboBox index can change before its callback runs.
        // Restore the actual revision while waiting for confirmation.
        if matches!(pending, Pending::LoadRevision { .. }) {
            self.display_revisions(ui);
        }
        if self.dirty {
            self.ask(ui,pending,"Dossier non enregistré","Abandonner les modifications non enregistrées ? Les révisions déjà enregistrées seront conservées.","Abandonner");
            Ok(())
        } else {
            self.execute_pending(ui, pending)
        }
    }
    fn execute_pending(&mut self, ui: &App, p: Pending) -> Result<()> {
        match p {
            Pending::New => self.reset(ui)?,
            Pending::Home => self.go_home(ui)?,
            Pending::OpenPerson(m) => self.open_person(ui, &m, 0)?,
            Pending::LoadRevision { matricule, id, tab } => {
                self.load_revision(ui, &matricule, id, tab)?
            }
            Pending::Close => ui.hide()?,
            Pending::DeleteRevision { matricule, id, tab } => {
                self.session
                    .as_mut()
                    .context("Dossiers verrouillés.")?
                    .db
                    .delete_revision(&matricule, id)?;
                self.open_person(ui, &matricule, tab)?;
                self.search(ui)?;
                status(ui, "Révision supprimée.");
            }
            Pending::DeletePerson(m) => {
                self.session
                    .as_mut()
                    .context("Dossiers verrouillés.")?
                    .db
                    .delete_person(&m)?;
                if self.active.as_deref() == Some(m.as_str()) {
                    self.reset(ui)?;
                }
                self.search(ui)?;
                status(ui, "Dossier supprimé.");
            }
            Pending::Overwrite => self.save(ui, true)?,
            Pending::UseCurrentIdentity => self.calculate_with_identity(ui, true)?,
        }
        Ok(())
    }
    fn request_delete_person(&mut self, ui: &App, m: &str) {
        self.ask(ui,Pending::DeletePerson(m.into()),"Supprimer le dossier","Supprimer le dossier et toutes ses révisions ? Les fichiers exportés et sauvegardes ne sont pas supprimés.","Supprimer");
    }
    fn cancel_dialog(&mut self, ui: &App) {
        if matches!(self.pending, Some(Pending::Overwrite)) {
            self.pending = None;
            self.show_dialog(ui, "save");
        } else {
            self.close_dialog(ui);
        }
    }
    fn confirm_dialog(&mut self, ui: &App) -> Result<()> {
        let Some(p) = self.pending.take() else {
            self.close_dialog(ui);
            return Ok(());
        };
        // Keep the save popup available if overwrite fails validation.
        if matches!(p, Pending::Overwrite) {
            self.show_dialog(ui, "save");
        } else {
            self.close_dialog(ui);
        }
        self.execute_pending(ui, p)
    }
    fn reset(&mut self, ui: &App) -> Result<()> {
        self.active = None;
        self.revision = None;
        self.archive = None;
        self.fresh = false;
        self.dirty = false;
        self.set_input(ui, &Input::default());
        ui.set_tab(0);
        self.close_dialog(ui);
        clear_result(ui);
        self.refresh_revisions(ui)?;
        status(ui, "");
        Ok(())
    }
    fn open_person(&mut self, ui: &App, m: &str, tab: i32) -> Result<()> {
        let p = self.db()?.person(m)?;
        let rev = self.db()?.revisions(m)?;
        if let Some(r) = rev.first() {
            return self.show_revision(ui, m, r.id, tab, rev);
        }
        let mut v = Input::default();
        v.set_person(&p);
        self.set_input(ui, &v);
        self.active = Some(m.into());
        self.revision = None;
        self.archive = None;
        self.fresh = false;
        self.dirty = false;
        clear_result(ui);
        ui.set_tab(0);
        self.refresh_revisions(ui)?;
        status(ui, "Personne chargée — aucune carrière enregistrée.");
        Ok(())
    }
    fn load_revision(&mut self, ui: &App, m: &str, id: i64, tab: i32) -> Result<()> {
        let rows = self.db()?.revisions(m)?;
        self.show_revision(ui, m, id, tab, rows)
    }
    fn show_revision(
        &mut self,
        ui: &App,
        m: &str,
        id: i64,
        tab: i32,
        rows: Vec<Revision>,
    ) -> Result<()> {
        let a = self.db()?.load(m, id)?;
        self.set_input(ui, &a.input);
        self.active = Some(m.into());
        self.revision = Some(id);
        display(ui, &a.fiche, &self.links);
        self.archive = Some(a);
        self.fresh = false;
        self.dirty = false;
        ui.set_can_save(false);
        ui.set_tab(tab);
        self.close_dialog(ui);
        self.revisions = rows;
        self.display_revisions(ui);
        status(ui, "Révision chargée sans recalcul.");
        Ok(())
    }
    fn calculate(&mut self, ui: &App) -> Result<()> {
        self.calculate_with_identity(ui, false)
    }
    fn calculate_with_identity(&mut self, ui: &App, accepted: bool) -> Result<()> {
        let mut v = self.input(ui);
        // The shared engine requires an identity. This anonymous marker lives
        // only in the transient calculation and cannot be saved as a dossier.
        let p = if ui.get_quick() {
            v.matricule = "0000000000000".into();
            v.nom = "rapide".into();
            v.prenom = "Simulation".into();
            None
        } else {
            let m = self
                .active
                .as_deref()
                .context("Enregistrez d’abord la personne.")?;
            Some(self.db()?.person(m)?)
        };
        if let Some(person) = p.as_ref().filter(|_| accepted) {
            v.set_person(person);
            self.set_input(ui, &v);
        }
        if !self.validate_submission(ui, &v, true) {
            return Ok(());
        }
        if !ui.get_quick() && Some(v.person()?) != p {
            self.ask(
                ui,
                Pending::UseCurrentIdentity,
                "Identité historique",
                "Utiliser les données de la personne enregistrée pour le nouveau calcul ?",
                "Utiliser l’identité actuelle",
            );
            return Ok(());
        }
        let (input, d, result, fiche) = match presentation::simulate(&v, &self.rf) {
            Ok(values) => values,
            Err(err) if err.is::<DateLimit>() => {
                let errors = FormErrors {
                    entry:ss("La carrière dépasse la limite des dates. Vérifiez la date d’entrée et les échéances."),
                    ..Default::default()
                };
                ui.set_form_errors(errors);
                Self::reveal_errors(ui, None);
                return Ok(());
            }
            Err(err) => return Err(err),
        };
        let pdf = exports::pdf(&d, &result, &fiche, &self.rf)?;
        display(ui, &fiche, &self.links);
        self.archive = Some(Archive {
            input,
            result,
            fiche,
            pdf,
        });
        self.fresh = !ui.get_quick();
        self.dirty = true;
        ui.set_can_save(self.fresh);
        ui.set_tab(1);
        self.refresh_active(ui);
        status(
            ui,
            if ui.get_quick() {
                "Simulation sans enregistrement. Les PDF exportés ne sont pas chiffrés."
            } else {
                "Calcul effectué — Enregistrez la carrière si souhaité."
            },
        );
        Ok(())
    }
    fn save(&mut self, ui: &App, overwrite: bool) -> Result<()> {
        ensure!(self.fresh, "Effectuez d'abord un calcul.");
        let m = self
            .active
            .as_deref()
            .ok_or_else(|| anyhow!("Personne non enregistrée."))?;
        let a = self
            .archive
            .as_ref()
            .ok_or_else(|| anyhow!("Aucun résultat."))?;
        let id = self
            .session
            .as_mut()
            .context("Dossiers verrouillés.")?
            .db
            .save(
                m,
                a,
                self.revision,
                overwrite,
                ui.get_description().as_str(),
            )?;
        self.revision = Some(id);
        self.fresh = false;
        self.dirty = false;
        ui.set_can_save(false);
        self.close_dialog(ui);
        self.refresh_revisions(ui)?;
        self.search(ui)?;
        status(ui, "Carrière enregistrée.");
        Ok(())
    }
    fn action(&mut self, ui: &App, cmd: &str) -> Result<()> {
        if ui.get_quick()
            && !matches!(
                cmd,
                "new" | "calculate" | "add-period" | "pdf" | "dialog-confirm" | "dialog-cancel"
            )
        {
            return Ok(());
        }
        // Ignore all background actions while a popup is active, including stale
        // native menu events and callbacks queued before it appeared.
        let mode = ui.get_dialog_mode();
        if !mode.is_empty() {
            return match (mode.as_str(), cmd) {
                ("save" | "rename", "description-edited") => {
                    ui.set_dialog_error("".into());
                    Ok(())
                }
                (_, "dialog-cancel") => {
                    self.cancel_dialog(ui);
                    Ok(())
                }
                ("confirm", "dialog-confirm") => self.confirm_dialog(ui),
                ("save", "save-new") => self.save(ui, false),
                ("save", "save-overwrite") if self.revision.is_some() => {
                    self.ask(
                        ui,
                        Pending::Overwrite,
                        "Remplacer la révision",
                        "Remplacer définitivement le contenu de la révision ouverte ?",
                        "Remplacer",
                    );
                    Ok(())
                }
                ("rename", "rename") => {
                    if let (Some(m), Some(id)) = (&self.active, self.revision) {
                        self.session
                            .as_mut()
                            .context("Dossiers verrouillés.")?
                            .db
                            .rename(m, id, ui.get_description().as_str())?;
                        self.close_dialog(ui);
                        self.refresh_revisions(ui)?;
                        status(ui, "Description modifiée.");
                    }
                    Ok(())
                }
                _ => Ok(()),
            };
        }
        match cmd {
            "new" => self.request_navigation(ui, Pending::New)?,
            "save-person" => {
                ensure!(self.active.is_none(), "Personne déjà enregistrée.");

                let mut v = self.input(ui);
                if !self.validate_submission(ui, &v, false) {
                    return Ok(());
                }
                let p = match self
                    .session
                    .as_mut()
                    .context("Dossiers verrouillés.")?
                    .db
                    .create_person(&v)
                {
                    Ok(p) => p,
                    Err(err) if err.is::<DuplicateMatricule>() => {
                        let mut e = ui.get_form_errors();
                        e.matricule = ss(err.to_string());
                        ui.set_form_errors(e);
                        Self::reveal_errors(ui, None);
                        return Ok(());
                    }
                    Err(err) => return Err(err),
                };
                v.set_person(&p);
                self.set_input(ui, &v);
                self.active = Some(p.matricule);
                self.dirty = false;
                self.refresh_revisions(ui)?;
                self.search(ui)?;
                status(ui, "Personne enregistrée. Renseignez la carrière.");
            }
            "calculate" => self.calculate(ui)?,
            "add-period" => {
                if self.periods.len() < 100 {
                    self.periods.push(PeriodInput {
                        employeur: "".into(),
                        debut: "".into(),
                        fin: "".into(),
                    });
                    self.set_periods(ui);
                    self.changed(ui, "period");
                }
            }
            "save-dialog" => {
                if self.fresh {
                    ui.set_description("".into());
                    self.show_dialog(ui, "save");
                }
            }
            "rename-dialog" => {
                if let Some(r) = self.revisions.iter().find(|r| Some(r.id) == self.revision) {
                    ui.set_description(ss(&r.description));
                    self.show_dialog(ui, "rename");
                }
            }
            "reload" => {
                if let (Some(m), Some(id)) = (self.active.clone(), self.revision) {
                    self.request_navigation(
                        ui,
                        Pending::LoadRevision {
                            matricule: m,
                            id,
                            tab: ui.get_tab(),
                        },
                    )?;
                }
            }
            "delete-revision" => {
                if let (Some(m), Some(id)) = (self.active.clone(), self.revision) {
                    self.ask(ui,Pending::DeleteRevision{matricule:m,id,tab:ui.get_tab()},"Supprimer la révision","Supprimer définitivement la révision ? La personne et les autres révisions seront conservées. Les modifications non enregistrées seront abandonnées.","Supprimer");
                }
            }
            "delete-person" => {
                if let Some(m) = self.active.clone() {
                    self.request_delete_person(ui, &m);
                }
            }
            "pdf" => self.start_export(ui)?,
            _ => {}
        }
        Ok(())
    }
}
fn atomic_write(path: &Path, data: &[u8]) -> Result<()> {
    use std::io::Write;
    let parent = path.parent().unwrap_or(Path::new("."));
    let mut tmp = tempfile::NamedTempFile::new_in(parent)?;
    tmp.write_all(data)?;
    tmp.as_file().sync_all()?;
    tmp.persist(path)?;
    Ok(())
}
fn vault_dir() -> Result<PathBuf> {
    let root = if cfg!(windows) {
        std::env::var_os("LOCALAPPDATA").map(PathBuf::from)
    } else {
        std::env::var_os("XDG_DATA_HOME")
            .map(PathBuf::from)
            .or_else(|| std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".local/share")))
    }
    .ok_or_else(|| anyhow!("Dossier de données local introuvable."))?;
    Ok(root.join("Carrieres LU Rust").join("coffre-v1"))
}
fn connect(ui: &App, state: Rc<RefCell<State>>) {
    macro_rules! handler {
        ($name:ident, |$s:ident,$u:ident $(,$arg:ident)*| $body:block) => {{
            let state=state.clone();
            let weak=ui.as_weak();
            ui.$name(move |$($arg),*| {
                if let Some($u)=weak.upgrade() {
                    if $u.get_dialog_busy() || !$u.get_page().is_empty() || security::lock_pending() { return; }
                    // Native focus/menu events may be reentrant. Never panic on a
                    // RefCell borrow or allow unrelated commands to change the active dossier.
                    if !$u.get_dialog_mode().is_empty() {return;}
                    #[allow(unused_mut)]
                    let Ok(mut $s)=state.try_borrow_mut() else {return;};
                    if $s.session.is_none() && !$u.get_quick() {return;}
                    $s.security.activity();
                    let result: Result<()> = $body;
                    if let Err(e)=result {error(&$u,e);}
                }
            });
        }}
    }
    security::connect_security(ui, state.clone());
    let weak = ui.as_weak();
    let action_state = state.clone();
    ui.on_action(move |cmd| {
        let Some(ui) = weak.upgrade() else { return };
        let Ok(mut state) = action_state.try_borrow_mut() else {
            return;
        };
        // A locked draft can still be discarded on exit. Only that specific
        // confirmation is allowed to bypass the normal workspace guard.
        let closing = matches!(state.pending, Some(Pending::Close))
            && matches!(cmd.as_str(), "dialog-cancel" | "dialog-confirm");
        if ui.get_dialog_busy()
            || security::lock_pending()
            || (!closing
                && (!ui.get_page().is_empty() || (state.session.is_none() && !ui.get_quick())))
        {
            return;
        }
        state.security.activity();
        if let Err(e) = state.action(&ui, cmd.as_str()) {
            error(&ui, e);
        }
    });
    handler!(on_changed, |s, u, field| {
        s.changed(&u, field.as_str());
        Ok(())
    });
    handler!(on_status_changed, |s, u, i| {
        u.set_status_index(i);
        u.set_duration_index(0);
        s.set_groups(&u, "");
        s.set_subgroups(&u, "");
        s.changed(&u, "status");
        Ok(())
    });
    handler!(on_group_changed, |s, u, i| {
        u.set_group_index(i);
        s.set_subgroups(&u, "");
        s.changed(&u, "group");
        Ok(())
    });
    handler!(on_subgroup_changed, |s, u, i| {
        u.set_subgroup_index(i);
        s.sub_flags(&u);
        s.changed(&u, "subgroup");
        Ok(())
    });
    handler!(on_period_changed, |s, u, i, col, value| {
        if let Some(p) = s.periods.get_mut(i as usize) {
            match col {
                0 => p.employeur = value.to_string(),
                1 => p.debut = value.to_string(),
                _ => p.fin = value.to_string(),
            };
            // Store the changed row in the persistent model, so tab changes do not
            // recreate an input with an old value. Never replace the whole model.
            let row = period_row(p);
            if s.period_rows.row_data(i as usize).as_ref() != Some(&row) {
                s.period_rows.set_row_data(i as usize, row);
            }
            if let Some(mut errors) = s.period_errors.row_data(i as usize) {
                let error = match col {
                    0 => &mut errors.employer,
                    1 => &mut errors.start,
                    _ => &mut errors.end,
                };
                if !error.is_empty() {
                    *error = ss("");
                    s.period_errors.set_row_data(i as usize, errors);
                }
            }
            s.changed(&u, "period");
        }
        Ok(())
    });
    handler!(on_period_remove, |s, u, i| {
        if (i as usize) < s.periods.len() {
            s.periods.remove(i as usize);
            s.set_periods(&u);
            s.changed(&u, "period");
        }
        Ok(())
    });
    handler!(on_revision_changed, |s, u, i| {
        if let Some(r) = s.revisions.get(i as usize) {
            let id = r.id;
            if Some(id) != s.revision {
                if let Some(m) = s.active.clone() {
                    if let Err(e) = s.request_navigation(
                        &u,
                        Pending::LoadRevision {
                            matricule: m,
                            id,
                            tab: u.get_tab(),
                        },
                    ) {
                        error(&u, e);
                    }
                }
            }
        }
        Ok(())
    });
    let search_timer = Rc::new(slint::Timer::default());
    let timer = search_timer.clone();
    handler!(on_search, |s, u| {
        timer.stop();
        s.search(&u)
    });
    let weak = ui.as_weak();
    let search_state = state.clone();
    ui.on_search_edited(move || {
        let weak = weak.clone();
        let state = search_state.clone();
        search_timer.start(
            slint::TimerMode::SingleShot,
            std::time::Duration::from_millis(180),
            move || {
                if let Some(u) = weak.upgrade() {
                    if u.get_tab() == 3 && u.get_dialog_mode().is_empty() {
                        if let Ok(s) = state.try_borrow() {
                            if let Err(e) = s.search(&u) {
                                error(&u, e);
                            }
                        }
                    }
                }
            },
        );
    });
    handler!(on_person_open, |s, u, m| {
        s.request_navigation(&u, Pending::OpenPerson(m.to_string()))
    });
    handler!(on_person_delete, |s, u, m| {
        s.request_delete_person(&u, m.as_str());
        Ok(())
    });
    let weak = ui.as_weak();
    ui.on_open_link(move |s| {
        if weak
            .upgrade()
            .is_some_and(|u| u.get_dialog_mode().is_empty())
            && presentation::legal_url(s.as_str())
        {
            let _ = open::that(s.as_str());
        }
    });
    ui.on_format_date(|s| ss(digits_date(s.as_str())));
    let weak = ui.as_weak();
    ui.window().on_close_requested(move || {
        let Some(u) = weak.upgrade() else {
            return slint::CloseRequestResponse::HideWindow;
        };
        let Ok(mut s) = state.try_borrow_mut() else {
            return slint::CloseRequestResponse::KeepWindowShown;
        };
        if u.get_dialog_busy() || !u.get_dialog_mode().is_empty() {
            return slint::CloseRequestResponse::KeepWindowShown;
        }
        if s.dirty || s.security.unsaved() {
            s.ask(
                &u,
                Pending::Close,
                "Dossier non enregistré",
                "Abandonner les modifications non enregistrées et fermer l’application ?",
                "Fermer sans enregistrer",
            );
            slint::CloseRequestResponse::KeepWindowShown
        } else {
            slint::CloseRequestResponse::HideWindow
        }
    });
}
fn demo() -> Input {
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
fn snapshot(ui: &App, path: &Path) -> Result<()> {
    slint::platform::update_timers_and_animations();
    let buf = ui.window().take_snapshot()?;
    let mut ppm = format!("P6\n{} {}\n255\n", buf.width(), buf.height()).into_bytes();
    for px in buf.as_bytes().as_chunks::<4>().0 {
        ppm.extend_from_slice(&px[..3]);
    }
    std::fs::write(path, ppm)?;
    Ok(())
}
fn self_test(out: &Path, headless: bool) -> Result<()> {
    use slint::platform::{
        software_renderer::{MinimalSoftwareWindow, RepaintBufferType},
        Platform, WindowAdapter,
    };
    if headless {
        struct TestPlatform;
        impl Platform for TestPlatform {
            fn create_window_adapter(&self) -> Result<Rc<dyn WindowAdapter>, slint::PlatformError> {
                Ok(MinimalSoftwareWindow::new(RepaintBufferType::NewBuffer))
            }
        }
        slint::platform::set_platform(Box::new(TestPlatform))?;
    }
    std::fs::create_dir_all(out)?;
    let temp = tempfile::tempdir()?;
    let mut initial = State::new(temp.path().join("coffre"))?;
    let started = std::time::Instant::now();
    let ui = App::new().map_err(renderer_startup)?;
    initial.go_home(&ui)?;
    let state = Rc::new(RefCell::new(initial));
    connect(&ui, state.clone());
    ui.window().set_size(slint::PhysicalSize::new(1120, 800));
    ui.show().map_err(renderer_startup)?;
    std::fs::write(out.join("DEMARRAGE.txt"),format!("Création et affichage initial de la fenêtre hors lancement du processus et déverrouillage : {:.1} ms", started.elapsed().as_secs_f64()*1000.))?;
    security::self_test(&ui, &state, out, headless)?;
    // Switch careers with populated dates. Irrelevant values must not leak into a new calculation.
    let mut transport = demo();
    transport.groupe = "C2bis".into();
    transport.sous_groupe_id = "C2bis_TRANSPORT".into();
    transport.examen = "2004-01-01".into();
    transport.examen_2 = "2015-01-01".into();
    transport.formation_12 = "2013-01-01".into();
    state.borrow_mut().set_input(&ui, &transport);
    ensure!(
        ui.get_transport() && ui.get_needs_exam() && ui.get_needs_training12(),
        "Champs transport manquants."
    );
    ui.invoke_status_changed(1);
    ensure!(
        !ui.get_transport()
            && ui.get_exam2().is_empty()
            && ui.get_exam().is_empty()
            && ui.get_training12().is_empty(),
        "Dates masquées conservées."
    );
    state.borrow_mut().reset(&ui)?;
    // Real UI field properties and save actions, not just the standalone validator.
    let mut v = demo();
    state.borrow_mut().set_input(&ui, &v);
    ui.set_birth("31-02-1970".into());
    ui.set_matricule("123".into());
    ui.set_surname("".into());
    ui.set_firstname(" ".into());
    ui.invoke_changed("birth".into());
    ensure!(
        ui.get_form_errors() == FormErrors::default() && ui.get_error_message().is_empty(),
        "Aucune erreur pendant la saisie"
    );
    ui.invoke_action("save-person".into());
    let errors = ui.get_form_errors();
    ensure!(
        !errors.birth.is_empty()
            && !errors.matricule.is_empty()
            && !errors.surname.is_empty()
            && !errors.firstname.is_empty()
            && errors.entry.is_empty()
            && ui.get_error_message().is_empty(),
        "Date de naissance : erreur locale, pas dans le pied de page"
    );
    ensure!(!ui.get_saved_person(), "Personne invalide non enregistrée");
    if headless {
        snapshot(&ui, &out.join("validation-naissance.ppm"))?;
    }
    ui.set_birth("17-03-1970".into());
    ui.invoke_changed("birth".into());
    ensure!(
        ui.get_form_errors().birth.is_empty(),
        "Correction immédiate de la naissance"
    );
    state.borrow_mut().reset(&ui)?;
    for i in 0..2 {
        if i == 1 {
            v.statut = "EMPLOYE".into();
            v.sous_groupe_id = "E_B1_ENSEIGNEMENT".into();
            v.matricule = "0000000000002".into();
        }
        state.borrow_mut().set_input(&ui, &v);
        ui.invoke_action("save-person".into());
        ensure!(
            ui.get_saved_person() && ui.get_error_message().is_empty(),
            "Enregistrement: {}",
            ui.get_error_message()
        );
        ui.invoke_action("calculate".into());
        ensure!(
            ui.get_can_save() && ui.get_tab() == 1,
            "Calcul: {}",
            ui.get_error_message()
        );
        let a = state.borrow().archive.as_ref().unwrap().clone();
        ui.invoke_action("save-dialog".into());
        if i == 0 {
            state.borrow_mut().tick(&ui, true)?;
            ensure!(
                ui.get_dialog_mode().is_empty()
                    && ui.get_results().row_count() == 0
                    && ui.get_surname().is_empty()
                    && !ui.get_can_export()
                    && !ui.get_can_save(),
                "Données accessibles après verrouillage"
            );
            ui.invoke_action(ss("save-new"));
            ui.set_credential(ss(security::TEST_PASSWORD));
            ui.invoke_security(ss("submit"));
            ensure!(
                ui.get_results().row_count() > 0 && ui.get_can_save() && ui.get_can_export(),
                "Calcul non restauré"
            );
            ui.invoke_action(ss("save-dialog"));
        }
        ui.set_description("Test fictif".into());
        ui.invoke_action("save-new".into());
        ensure!(
            ui.get_has_revision() && !ui.get_can_save() && ui.get_error_message().is_empty(),
            "Révision: {}",
            ui.get_error_message()
        );
        let label = ui
            .get_revisions()
            .row_data(0)
            .context("Libellé de révision manquant.")?;
        ensure!(
            label.contains(if i == 0 { "FON - B1" } else { "EC - B1" })
                && !label.contains(':')
                && ui.get_revision_dates().matches(':').count() == 2,
            "Statut, groupe ou dates de révision incorrects."
        );
        ensure!(
            ui.get_needs_exam() == (i == 0) && !ui.get_transport(),
            "Champs d’examen incorrects."
        );
        if i == 0 {
            ensure!(
                ui.get_results()
                    .iter()
                    .filter(|row| row.f.contains("Examen de promotion supposé réussi"))
                    .count()
                    == 1,
                "Remarque d’examen répétée."
            );
            ui.invoke_security(ss("links"));
            ensure!(
                ui.get_page() == "links" && ui.get_link_items().row_count() == 6,
                "Paramètres des liens inaccessibles."
            );
            if headless {
                snapshot(&ui, &out.join("liens.ppm"))?;
            }
            let items = ui.get_link_items();
            let mut item = items.row_data(0).unwrap();
            let original = item.original.clone();
            item.url = ss("https://example.net/");
            items.set_row_data(0, item.clone());
            ui.invoke_security(ss("links-save"));
            ensure!(
                ui.get_page() == "links" && !items.row_data(0).unwrap().error.is_empty(),
                "Adresse externe acceptée."
            );
            let edited = "https://legilux.public.lu/eli/etat/leg/rgd/2017/07/28/a678";
            item.url = ss(edited);
            items.set_row_data(0, item);
            ui.invoke_security(ss("links-save"));
            ensure!(
                ui.get_page().is_empty()
                    && ui.get_conditions().iter().any(|r| r.url == edited)
                    && ui.get_can_export(),
                "Lien enregistré non appliqué."
            );
            let loaded = State::new(temp.path().join("coffre"))?;
            ensure!(
                loaded.links.resolve(&original) == Some(edited),
                "Paramètre non persisté."
            );
            ui.invoke_security(ss("links"));
            let items = ui.get_link_items();
            let mut item = items.row_data(0).unwrap();
            item.url = original.clone();
            items.set_row_data(0, item);
            ui.invoke_security(ss("links-save"));
            ensure!(
                ui.get_conditions().iter().any(|r| r.url == original),
                "Lien par défaut non rétabli."
            );
            ui.invoke_security(ss("links"));
            ui.invoke_security(ss("links-cancel"));
            ensure!(
                ui.get_page().is_empty() && ui.get_tab() == 1,
                "Annulation des paramètres impossible."
            );
        }
        let s = state.borrow();
        let m = s.active.clone().unwrap();
        let id = s.revision.unwrap();
        ensure!(s.db()?.load(&m, id)?.fiche == a.fiche, "Archive différente");
        drop(s);
        security::test_export(
            &mut state.borrow_mut(),
            &ui,
            out.join(format!("test-{i}.pdf")),
        )?;
        if headless && i == 0 {
            for tab in 0..4 {
                ui.set_tab(tab);
                if tab == 3 {
                    ui.invoke_search();
                }
                snapshot(&ui, &out.join(format!("tab-{tab}.ppm")))?;
            }
        }
        ui.invoke_action("new".into());
    }
    state.borrow_mut().set_input(&ui, &v);
    ui.invoke_action("save-person".into());
    ensure!(
        !ui.get_form_errors().matricule.is_empty() && ui.get_error_message().is_empty(),
        "Doublon signalé sur le matricule"
    );
    state.borrow_mut().reset(&ui)?;
    ui.set_tab(3);
    ui.set_search_m("0000000000002".into());
    ui.invoke_search();
    ensure!(
        ui.get_people().row_count() == 1
            && ui.get_people().row_data(0).unwrap().matricule == "0000000000002",
        "Recherche immédiate par matricule"
    );
    ui.set_search_m("".into());
    ui.invoke_search();
    ensure!(
        ui.get_people().row_count() == 2,
        "Liste des personnes actualisée"
    );
    if headless {
        // Exercise the non-button part of the only visible row at 1120 x 800.
        use slint::platform::{PointerEventButton, WindowEvent};
        ui.set_search_m(ss("0000000000001"));
        ui.set_search_n(ss("xem"));
        ui.invoke_search();
        ensure!(
            ui.get_people().row_count() == 1,
            "Recherche partielle impossible."
        );
        snapshot(&ui, &out.join("recherche.ppm"))?;
        let position = slint::LogicalPosition::new(220., 365.);
        let button = PointerEventButton::Left;
        for _ in 0..2 {
            ui.window()
                .dispatch_event(WindowEvent::PointerPressed { position, button });
            ui.window()
                .dispatch_event(WindowEvent::PointerReleased { position, button });
        }
        ui.set_search_m(ss(""));
        ui.set_search_n(ss(""));
    } else {
        ui.invoke_person_open("0000000000001".into());
    }
    ensure!(
        ui.get_saved_person() && ui.get_has_revision() && ui.get_can_export(),
        "Ouverture de la personne"
    );
    // The loaded person remains selected while date mistakes are corrected.
    let saved_id = state.borrow().revision.unwrap();
    let mut invalid = demo();
    invalid.groupe.clear();
    invalid.sous_groupe_id.clear();
    invalid.reduction = "13".into();
    invalid.nomination_provisoire = "1998-09-02".into();
    invalid.examen = "1999-01-01".into();
    invalid.formation_12 = "2021-01-01".into();
    invalid.formation_30 = "2020-01-01".into();
    invalid.periodes = vec![
        PeriodInput {
            employeur: "Période fictive A".into(),
            debut: "1991-01-01".into(),
            fin: "1993-01-01".into(),
        },
        PeriodInput {
            employeur: "A".repeat(201),
            debut: "1992-01-01".into(),
            fin: "1994-01-01".into(),
        },
        PeriodInput {
            employeur: "".into(),
            debut: "1960-01-01".into(),
            fin: "1999-01-01".into(),
        },
        PeriodInput {
            employeur: "".into(),
            debut: "1995-01-01".into(),
            fin: "".into(),
        },
    ];
    state.borrow_mut().set_input(&ui, &invalid);
    ui.invoke_changed("entry".into());
    ensure!(
        ui.get_form_errors() == FormErrors::default()
            && ui
                .get_period_errors()
                .iter()
                .all(|p| p == PeriodError::default())
            && ui.get_error_message().is_empty(),
        "Pas de validation avant calcul"
    );
    ui.invoke_action("calculate".into());
    let errors = ui.get_form_errors();
    ensure!(
        !errors.group_error.is_empty()
            && !errors.subgroup_error.is_empty()
            && !errors.reduction.is_empty()
            && !ui
                .get_period_errors()
                .row_data(1)
                .unwrap()
                .employer
                .is_empty()
            && !errors.entry.is_empty()
            && errors.training30.is_empty()
            && errors.exam.is_empty(),
        "Erreurs sur les dates concernées"
    );
    ensure!(
        !ui.get_can_save() && ui.get_tab() == 0 && ui.get_error_message().is_empty(),
        "Calcul bloqué sans erreur de date dans le pied de page"
    );
    ensure!(
        !ui.get_period_errors().row_data(0).unwrap().end.is_empty()
            && !ui.get_period_errors().row_data(1).unwrap().start.is_empty()
            && !ui.get_period_errors().row_data(2).unwrap().start.is_empty()
            && !ui.get_period_errors().row_data(2).unwrap().end.is_empty()
            && !ui.get_period_errors().row_data(3).unwrap().end.is_empty(),
        "Chevauchement, bornes et date manquante sur les lignes concernées"
    );
    if headless {
        ui.window().set_size(slint::PhysicalSize::new(1120, 1450));
        snapshot(&ui, &out.join("validation-formulaire.ppm"))?;
        ui.window().set_size(slint::PhysicalSize::new(1120, 800));
    }
    invalid.groupe = "B1".into();
    invalid.sous_groupe_id = "B1_ADMIN".into();
    state.borrow_mut().set_input(&ui, &invalid);
    ui.invoke_action("calculate".into());
    ensure!(
        !ui.get_form_errors().training30.is_empty(),
        "Contrôle des formations B1"
    );
    ui.set_entry_date("01-09-1998".into());
    ui.invoke_changed("entry".into());
    ui.set_reduction("0".into());
    ui.invoke_changed("reduction".into());
    ensure!(
        ui.get_form_errors().exam.is_empty() && !ui.get_form_errors().training30.is_empty(),
        "Dépendances vérifiées uniquement au calcul"
    );
    ui.invoke_action("calculate".into());
    ensure!(
        ui.get_form_errors().entry.is_empty() && !ui.get_form_errors().exam.is_empty(),
        "Correction de la date d’entrée et recalcul des dépendances"
    );
    ui.invoke_period_changed(1, 1, "01-01-1993".into());
    ui.set_tab(2);
    ui.set_tab(0);
    ensure!(
        ui.get_periods().row_data(1).unwrap().start_date == "01-01-1993",
        "Date saisie conservée au changement d’onglet"
    );
    ui.invoke_action("calculate".into());
    ensure!(
        ui.get_period_errors().row_data(0).unwrap().end.is_empty()
            && ui.get_period_errors().row_data(1).unwrap().start.is_empty(),
        "Correction du chevauchement sur les deux lignes"
    );
    ui.invoke_period_remove(2);
    ui.invoke_action("calculate".into());
    ensure!(
        ui.get_period_errors().row_count() == 3
            && !ui.get_period_errors().row_data(2).unwrap().end.is_empty(),
        "Erreurs réindexées après suppression d’une période"
    );
    if headless {
        snapshot(&ui, &out.join("validation-entree.ppm"))?;
    }
    // Q01 : fin à la date d'entrée acceptée, lendemain refusé dans le formulaire.
    let mut boundary = demo();
    boundary.periodes = vec![PeriodInput {
        employeur: "Période fictive".into(),
        debut: "1998-07-01".into(),
        fin: "1998-09-02".into(),
    }];
    state.borrow_mut().set_input(&ui, &boundary);
    ui.invoke_action("calculate".into());
    ensure!(
        ui.get_tab() == 0
            && ui.get_period_errors().row_data(0).unwrap().end
                == "Au plus tard à la date d’entrée.",
        "Fin postérieure à la date d’entrée refusée"
    );
    ui.invoke_period_changed(0, 2, "01-09-1998".into());
    ui.invoke_action("calculate".into());
    ensure!(
        ui.get_tab() == 1
            && ui.get_period_errors().row_data(0).unwrap().end.is_empty()
            && state
                .borrow()
                .archive
                .as_ref()
                .is_some_and(|a| a.result.bonification_mois == 26),
        "Fin égale à la date d’entrée admise, 26 mois sans double comptabilisation"
    );
    ui.set_tab(0);
    if headless {
        let mut lower = demo();
        lower.formation_30 = "31-02-2020".into();
        state.borrow_mut().set_input(&ui, &lower);
        snapshot(&ui, &out.join("avant-validation.ppm"))?;
        ensure!(
            state.borrow().input(&ui).sous_groupe_id == lower.sous_groupe_id
                && state.borrow().input(&ui).groupe == lower.groupe,
            "Sélection conservée après le rendu"
        );
        ui.invoke_action("calculate".into());
        snapshot(&ui, &out.join("validation-formation.ppm"))?;
        let mut periods = demo();
        for year in 1975..1995 {
            periods.periodes.push(PeriodInput {
                employeur: format!("Période {year}"),
                debut: format!("{year}-01-01"),
                fin: format!("{year}-02-01"),
            });
        }
        periods.periodes[16].fin.clear();
        state.borrow_mut().set_input(&ui, &periods);
        snapshot(&ui, &out.join("avant-periodes.ppm"))?;
        ui.invoke_action("calculate".into());
        ensure!(
            ui.get_first_invalid_period() == 16,
            "Première période erronée"
        );
        snapshot(&ui, &out.join("validation-periodes.ppm"))?;
    }
    // Use 100 rows to exercise the edit path without a hardware-dependent timing assertion.
    let mut many = demo();
    many.periodes = (0..100)
        .map(|_| PeriodInput {
            employeur: String::new(),
            debut: String::new(),
            fin: String::new(),
        })
        .collect();
    state.borrow_mut().set_input(&ui, &many);
    ui.invoke_changed("entry".into());
    let rows_model = ui.get_periods();
    let errors_model = ui.get_period_errors();
    let results_model = ui.get_results();
    let start = std::time::Instant::now();
    for i in 0..100 {
        ui.invoke_period_changed(i, 1, "01-01-1990".into());
    }
    let elapsed = start.elapsed();
    ensure!(
        ui.get_periods() == rows_model
            && ui.get_period_errors() == errors_model
            && ui.get_results() == results_model,
        "Modèles stables pendant la saisie"
    );
    std::fs::write(out.join("VALIDATION.txt"),
        format!("Validation sur demande des champs d’identité et de carrière, périodes et chevauchements OK\n100 modifications avec 100 périodes : {:.1} ms (callbacks uniquement, sans temps de rendu)\n", elapsed.as_secs_f64()*1000.0))?;
    state
        .borrow_mut()
        .load_revision(&ui, "0000000000001", saved_id, 0)?;
    // Regression: opening another dossier while the save popup is visible,
    // cancelling the save, and navigating with unsaved changes must never crash
    // or accidentally save to the wrong matricule.
    let first = "0000000000001";
    let second = "0000000000002";
    ui.invoke_action("calculate".into());
    ensure!(ui.get_can_save(), "Recalcul avant dialogue");
    ui.invoke_action("save-dialog".into());
    ensure!(
        ui.get_dialog_mode() == "save" && ui.get_description().is_empty(),
        "Dialogue de sauvegarde"
    );
    if headless {
        snapshot(&ui, &out.join("revision-popup.ppm"))?;
    }
    ui.invoke_person_open(second.into());
    ui.invoke_action("new".into());
    ui.invoke_action("delete-person".into());
    ensure!(
        ui.get_dialog_mode() == "save" && state.borrow().active.as_deref() == Some(first),
        "Navigation interdite pendant le dialogue"
    );
    ui.invoke_action("dialog-cancel".into());
    ensure!(
        ui.get_dialog_mode().is_empty() && ui.get_can_save(),
        "Annulation conserve le calcul"
    );
    ui.invoke_person_open(second.into());
    ensure!(
        ui.get_dialog_mode() == "confirm" && state.borrow().active.as_deref() == Some(first),
        "Confirmation de perte"
    );
    if headless {
        snapshot(&ui, &out.join("discard-popup.ppm"))?;
    }
    ui.invoke_action("dialog-cancel".into());
    ensure!(
        ui.get_dialog_mode().is_empty()
            && ui.get_can_save()
            && state.borrow().active.as_deref() == Some(first),
        "Annulation changement de personne"
    );
    ui.invoke_person_open(second.into());
    ui.invoke_action("dialog-confirm".into());
    ensure!(
        ui.get_dialog_mode().is_empty() && state.borrow().active.as_deref() == Some(second),
        "Changement de personne confirmé"
    );
    ensure!(
        state.borrow().db()?.revisions(first)?.len() == 1
            && state.borrow().db()?.revisions(second)?.len() == 1,
        "Aucune révision créée par annulation"
    );
    ui.invoke_person_open(first.into());
    ui.invoke_action("calculate".into());
    ui.invoke_action("save-dialog".into());
    ui.invoke_action("save-new".into());
    ensure!(
        ui.get_dialog_mode().is_empty() && !ui.get_can_save(),
        "Description vide autorisée"
    );
    {
        let s = state.borrow();
        let revs = s.db()?.revisions(first)?;
        ensure!(
            revs.len() == 2 && revs[0].numero == 2 && revs[0].description.is_empty(),
            "Nouvelle révision sans description"
        );
    }
    ui.invoke_action("calculate".into());
    ui.invoke_action("save-dialog".into());
    ui.set_description("Révision remplacée".into());
    ui.invoke_action("save-overwrite".into());
    ensure!(
        ui.get_dialog_mode() == "confirm",
        "Confirmation remplacement"
    );
    ui.invoke_action("dialog-cancel".into());
    ensure!(
        ui.get_dialog_mode() == "save" && ui.get_description() == "Révision remplacée",
        "Annulation conserve description"
    );
    ui.invoke_action("save-overwrite".into());
    ui.invoke_action("dialog-confirm".into());
    ensure!(
        ui.get_dialog_mode().is_empty()
            && state.borrow().db()?.revisions(first)?[0].description == "Révision remplacée"
            && state.borrow().db()?.revisions(first)?.len() == 2,
        "Remplacement confirmé"
    );
    ui.invoke_action("rename-dialog".into());
    ui.set_description("Nom modifié".into());
    ui.invoke_action("rename".into());
    ensure!(
        ui.get_dialog_mode().is_empty()
            && state.borrow().db()?.revisions(first)?[0].description == "Nom modifié",
        "Description modifiée"
    );
    // Selecting an older revision while dirty must prompt, restore the selector on
    // cancel, and only load the requested revision after confirmation.
    ui.invoke_action("calculate".into());
    ui.set_revision_index(1);
    ui.invoke_revision_changed(1);
    ensure!(
        ui.get_dialog_mode() == "confirm" && ui.get_revision_index() == 0,
        "Sélecteur stable pendant confirmation"
    );
    ui.invoke_action("dialog-cancel".into());
    ensure!(
        ui.get_can_save() && ui.get_revision_index() == 0,
        "Sélecteur stable après annulation"
    );
    ui.set_revision_index(1);
    ui.invoke_revision_changed(1);
    ui.invoke_action("dialog-confirm".into());
    ensure!(
        ui.get_dialog_mode().is_empty() && ui.get_revision_index() == 1 && !ui.get_can_save(),
        "Révision antérieure chargée"
    );
    std::fs::write(out.join("DIALOGUES.txt"),"Dialogue modal, navigation bloquée, annulations, révisions et changement de personne : OK\n")?;
    if !headless {
        slint::Timer::single_shot(std::time::Duration::from_millis(400), || {
            let _ = slint::quit_event_loop();
        });
        window_event_loop(&ui)?;
    }
    std::fs::write(
        out.join("RENDERER.txt"),
        format!(
            "Rendu : {}\n",
            std::env::var("SLINT_BACKEND").unwrap_or_else(|_| if headless {
                "headless-software".into()
            } else {
                "auto".into()
            })
        ),
    )?;
    std::fs::write(
        out.join("SUCCES.txt"),
        "Interface Slint, calcul, SQLCipher, PDF : OK\nDialogue modal, navigation bloquée, annulations et révisions : OK\n",
    )?;
    Ok(())
}
// Slint initializes OpenGL when the native window is shown, after backend
// selection has become immutable. Retry only a failed renderer startup in a
// new process; never restart an app that has reached interactive use.
const RENDERER_STARTUP_EXIT: i32 = 86;
#[derive(Debug)]
struct RendererStartupError(String);
impl std::fmt::Display for RendererStartupError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "Initialisation graphique : {}", self.0)
    }
}
impl std::error::Error for RendererStartupError {}
fn renderer_startup(e: slint::PlatformError) -> anyhow::Error {
    RendererStartupError(e.to_string()).into()
}
// Winit can defer native window creation until the event loop starts.
// A first-frame callback distinguishes that failure from a later runtime error.
fn window_event_loop(ui: &App) -> Result<()> {
    let gpu_attempt = std::env::var("CARRIERES_RENDERER_ATTEMPT").as_deref() == Ok("gpu");
    if !gpu_attempt {
        slint::run_event_loop()?;
        return Ok(());
    }
    let rendered = Rc::new(std::cell::Cell::new(false));
    let ready = rendered.clone();
    ui.window()
        .set_rendering_notifier(move |state, _| {
            if matches!(state, slint::RenderingState::AfterRendering) {
                ready.set(true);
            }
        })
        .map_err(|e| RendererStartupError(e.to_string()))?;
    match slint::run_event_loop() {
        Ok(()) => Ok(()),
        Err(e) if !rendered.get() => Err(renderer_startup(e)),
        Err(e) => Err(e.into()),
    }
}

#[cfg(windows)]
fn supervise_renderer() -> Result<Option<i32>> {
    use std::process::Command;
    // Explicit overrides are respected. Headless tests install their own backend.
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if std::env::var_os("CARRIERES_RENDERER_ATTEMPT").is_some()
        || std::env::var_os("SLINT_BACKEND").is_some()
        || args.first().is_some_and(|x| x == "--headless-test")
    {
        return Ok(None);
    }
    let exe = std::env::current_exe()?;
    let launch = |backend: &str, attempt: &str| -> Result<i32> {
        Ok(Command::new(&exe)
            .args(&args)
            .env("SLINT_BACKEND", backend)
            .env("CARRIERES_RENDERER_ATTEMPT", attempt)
            .status()?
            .code()
            .unwrap_or(1))
    };
    let code = launch("winit-femtovg", "gpu")?;
    if code != RENDERER_STARTUP_EXIT {
        return Ok(Some(code));
    }
    let code = launch("winit-software", "software")?;
    if code == 0 && args.first().is_some_and(|x| x == "--self-test") {
        if let Some(out) = args.get(1) {
            std::fs::write(
                Path::new(out).join("RENDERER.txt"),
                "FemtoVG indisponible : bascule automatique vers le rendu logiciel réussie.\n",
            )?;
        }
    }
    Ok(Some(code))
}

fn run() -> Result<()> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if args
        .first()
        .is_some_and(|x| x == "--self-test" || x == "--headless-test")
    {
        return self_test(
            Path::new(
                args.get(1)
                    .ok_or_else(|| anyhow!("Dossier de recette requis."))?,
            ),
            args[0] == "--headless-test",
        );
    }
    ensure!(args.is_empty(), "Cette version utilise un coffre chiffré distinct. L’ouverture directe d’une ancienne base est désactivée.");
    let ui = App::new().map_err(renderer_startup)?;
    let mut state = State::new(vault_dir()?)?;
    state.go_home(&ui)?;
    connect(&ui, Rc::new(RefCell::new(state)));
    ui.show().map_err(renderer_startup)?;
    #[cfg(windows)]
    let _listener = windows_security::Listener::install()?;
    window_event_loop(&ui)?;
    Ok(())
}
fn run_entry() -> Result<()> {
    #[cfg(windows)]
    if let Some(code) = supervise_renderer()? {
        std::process::exit(code);
    }
    run()
}
fn main() {
    if let Err(e) = run_entry() {
        // This special code is emitted before user interaction, only to the
        // supervising parent. No error popup or database reset on GPU fallback.
        if std::env::var("CARRIERES_RENDERER_ATTEMPT").as_deref() == Ok("gpu")
            && e.downcast_ref::<RendererStartupError>().is_some()
        {
            std::process::exit(RENDERER_STARTUP_EXIT);
        }
        if std::env::args_os().any(|a| a == "--self-test" || a == "--headless-test") {
            eprintln!("{e:#}");
            if let Some(out) = std::env::args_os().nth(2) {
                let _ = std::fs::create_dir_all(&out);
                let _ = std::fs::write(PathBuf::from(out).join("ERREUR.txt"), format!("{e:#}"));
            }
        } else {
            MessageDialog::new().set_title("Carrières LU — erreur").set_description("Impossible de démarrer ou d’ouvrir la base locale. Aucune réinitialisation automatique.").show();
        }
        std::process::exit(1);
    }
}
