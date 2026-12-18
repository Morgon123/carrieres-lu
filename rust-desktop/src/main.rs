#![cfg_attr(all(windows, not(debug_assertions)), windows_subsystem = "windows")]
use anyhow::{anyhow, ensure, Result};
use carrieres_lu_rust::{
    database::{Archive, Db, Revision},
    engine::*,
    exports,
    presentation::{self, Fiche},
};
use rfd::{FileDialog, MessageDialog};
use slint::{ComponentHandle, ModelRc, SharedString, VecModel};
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
fn digits_date(s: &str) -> String {
    if s.len() == 8 && s.bytes().all(|c| c.is_ascii_digit()) {
        format!("{}-{}-{}", &s[..2], &s[2..4], &s[4..])
    } else {
        s.to_owned()
    }
}
fn error(ui: &App, e: impl std::fmt::Display) {
    let message = ss(format!("{e}"));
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
fn conditions_rows(f: &Fiche) -> Vec<ConditionRow> {
    let mut out = vec![];
    let mut add = |t: &str, u: &str, head: bool, muted: bool| {
        out.push(ConditionRow {
            text: ss(t),
            url: ss(if presentation::legal_url(u) { u } else { "" }),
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
fn display(ui: &App, f: &Fiche) {
    ui.set_resume(ss(&f.resume));
    ui.set_retained(model(
        f.retenues
            .iter()
            .map(|l| table_row(&l.iter().map(string).collect::<Vec<_>>(), false))
            .collect(),
    ));
    ui.set_results(model(
        f.lignes
            .iter()
            .map(|l| table_row(l, l.first().is_some_and(|s| !s.is_empty())))
            .collect(),
    ));
    ui.set_conditions(model(conditions_rows(f)));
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
// A modal confirmation is a deferred operation, never a native nested event loop.
#[derive(Clone, Debug)]
enum Pending {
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
    db: Db,
    rf: Ref,
    active: Option<String>,
    revision: Option<i64>,
    revisions: Vec<Revision>,
    periods: Vec<PeriodInput>,
    group_ids: Vec<String>,
    sub_ids: Vec<String>,
    archive: Option<Archive>,
    fresh: bool,
    dirty: bool,
    pending: Option<Pending>,
}
impl State {
    fn new(db: Db) -> Result<Self> {
        Ok(Self {
            db,
            rf: Ref::new()?,
            active: None,
            revision: None,
            revisions: vec![],
            periods: vec![],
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
        let teach = id.ends_with("_ENSEIGNEMENT");
        ui.set_teaching(teach);
        ui.set_transport(id == "C2bis_TRANSPORT");
        ui.set_management(management(id));
        if ui.get_status_index() == 1 && teach {
            ui.set_exam("".into());
            ui.set_exam_failed(false);
        }
        if id != "C2bis_TRANSPORT" {
            ui.set_exam2("".into());
        }
    }
    fn set_periods(&self, ui: &App) {
        ui.set_periods(model(
            self.periods
                .iter()
                .map(|p| PeriodRow {
                    employer: ss(&p.employeur),
                    start_date: ss(&p.debut),
                    end_date: ss(&p.fin),
                })
                .collect(),
        ));
    }
    fn set_input(&mut self, ui: &App, v: &Input) {
        ui.set_matricule(ss(&v.matricule));
        ui.set_surname(ss(&v.nom));
        ui.set_firstname(ss(&v.prenom));
        ui.set_birth(ss(fmt(&v.naissance)));
        ui.set_status_index(if v.statut == "EMPLOYE" { 1 } else { 0 });
        self.set_groups(ui, &v.groupe);
        self.set_subgroups(ui, &v.sous_groupe_id);
        ui.set_duration_index(if v.duree_service == "36" { 1 } else { 0 });
        ui.set_reduction(ss(&v.reduction));
        ui.set_entry_date(ss(fmt(&v.nomination_provisoire)));
        ui.set_exam(ss(fmt(&v.examen)));
        ui.set_exam_failed(v.examen_non_reussi);
        ui.set_exam2(ss(fmt(&v.examen_2)));
        ui.set_training12(ss(fmt(&v.formation_12)));
        ui.set_training30(ss(fmt(&v.formation_30)));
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
        let v = self.input(ui);
        let label = if v.statut == "EMPLOYE" {
            "Période d’initiation"
        } else {
            "Service provisoire"
        };
        let calc = (|| -> Result<String> {
            let e = parse_date(&v.nomination_provisoire)?;
            let reduction = if v.reduction.is_empty() {
                0
            } else {
                v.reduction.parse::<i32>()?
            };
            ensure!((0..=12).contains(&reduction), "Réduction invalide");
            let n = v.duree_service.parse::<i32>()? - reduction;
            ensure!(n >= 12 && n <= 36, "Réduction invalide");
            let end = add_months(e, n)?;
            Ok(format!(
                "{label} (automatique)  |  Début : {}  |  Fin : {}  |  {} a. {} m.",
                fr(e),
                fr(end),
                n / 12,
                n % 12
            ))
        })();
        ui.set_auto_preview(ss(calc.unwrap_or_else(|_| {
            format!("{label} (automatique)  |  Renseignez une date d’entrée valide.")
        })));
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
            self.db.revisions(m)?
        } else {
            vec![]
        };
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
                    ss(format!(
                        "R{}{}  ({})",
                        r.numero,
                        if r.description.is_empty() {
                            String::new()
                        } else {
                            format!(" — {}", r.description)
                        },
                        r.modifie_utc
                            .get(..16)
                            .unwrap_or(&r.modifie_utc)
                            .replace('T', " ")
                            + " UTC"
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
                    self.revisions[i].cree_utc, self.revisions[i].modifie_utc
                )
            })
            .unwrap_or_default()));
        self.refresh_active(ui);
        Ok(())
    }
    fn search(&self, ui: &App) -> Result<()> {
        let people = self.db.search(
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
    fn live_validation(&self, ui: &App) {
        use chrono::Datelike;
        let v = self.input(ui);
        let mut errors = Vec::<String>::new();
        if !v.matricule.is_empty()
            && (v.matricule.len() != 13 || !v.matricule.bytes().all(|c| c.is_ascii_digit()))
        {
            errors.push("Matricule : 13 chiffres obligatoires.".into());
        }
        if !text_valid(&v.nom, 100)
            || !text_valid(&v.prenom, 100)
            || v.nom.chars().count() + v.prenom.chars().count() > 199
        {
            errors.push("Nom et prénom : 100 caractères chacun, 199 au total.".into());
        }
        let mut date = |s: &str, label: &str| -> Option<Date> {
            if s.is_empty() {
                return None;
            }
            match parse_date(s) {
                Ok(d) => Some(d),
                Err(_) => {
                    errors.push(format!("{label} : date complète et valide requise."));
                    None
                }
            }
        };
        let birth = date(&v.naissance, "Date de naissance");
        let entry = date(&v.nomination_provisoire, "Date d’entrée");
        let exam = date(&v.examen, "Examen");
        let exam2 = date(&v.examen_2, "Deuxième examen");
        let training12 = date(&v.formation_12, "Formation 12 jours");
        let training30 = date(&v.formation_30, "Formation 30 jours");
        let mut periods = vec![];
        for (i, p) in v.periodes.iter().enumerate() {
            let a = date(&p.debut, &format!("Période {} — début", i + 1));
            let b = date(&p.fin, &format!("Période {} — fin", i + 1));
            periods.push((a, b, i + 1));
        }
        if entry.is_some_and(|d| d.day() != 1 || birth.is_some_and(|b| d <= b)) {
            errors.push(
                "La date d’entrée doit être le premier du mois et postérieure à la naissance."
                    .into(),
            );
        }
        let reduction = if v.reduction.is_empty() {
            Some(0)
        } else {
            v.reduction
                .parse::<i32>()
                .ok()
                .filter(|n| (0..=12).contains(n) && v.reduction.bytes().all(|b| b.is_ascii_digit()))
        };
        if reduction.is_none() {
            errors.push("Réduction : un entier de 0 à 12 mois.".into());
        }
        if let Some(def) = entry.and_then(|e| {
            add_months(
                e,
                v.duree_service.parse::<i32>().unwrap_or(24) - reduction.unwrap_or(0),
            )
            .ok()
        }) {
            for (s, x) in [
                ("Examen", exam),
                ("Deuxième examen", exam2),
                ("Formation 12 jours", training12),
                ("Formation 30 jours", training30),
            ] {
                if x.is_some_and(|d| d <= def) {
                    errors.push(format!(
                        "{s} : date strictement postérieure au début de carrière."
                    ));
                }
            }
        }
        if matches!((exam,exam2),(Some(a),Some(b)) if b<=a) {
            errors.push("Deuxième examen postérieur au premier.".into());
        }
        if matches!((training12,training30),(Some(a),Some(b)) if b<=a) {
            errors.push("Formation 30 jours postérieure aux 12 jours.".into());
        }
        let mut ranges = vec![];
        for (a, b, i) in periods {
            if a.is_some_and(|x| birth.is_some_and(|y| x <= y) || entry.is_some_and(|y| x >= y))
                || b.is_some_and(|x| entry.is_some_and(|y| x >= y))
                || matches!((a,b),(Some(a),Some(b)) if b<a)
            {
                errors.push(format!("Période {i} : dates invalides."));
            }
            if let (Some(a), Some(b)) = (a, b) {
                if a < b {
                    ranges.push((a, b, i));
                }
            }
        }
        ranges.sort();
        let mut end = None;
        for (a, b, i) in ranges {
            if end.is_some_and(|e| a < e) {
                errors.push(format!("Période {i} : chevauchement."));
            }
            end = Some(end.map_or(b, |e: Date| e.max(b)));
        }
        let total = errors.len();
        let mut message = errors.into_iter().take(3).collect::<Vec<_>>().join("\n");
        if total > 3 {
            message.push_str(&format!("\n… {} autre(s) erreur(s).", total - 3));
        }
        ui.set_error_message(ss(message));
    }
    fn changed(&mut self, ui: &App) {
        self.archive = None;
        self.fresh = false;
        self.dirty = true;
        clear_result(ui);
        self.preview(ui);
        self.refresh_active(ui);
        self.live_validation(ui);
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
            self.refresh_revisions(ui)?;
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
            Pending::OpenPerson(m) => self.open_person(ui, &m, 0)?,
            Pending::LoadRevision { matricule, id, tab } => {
                self.load_revision(ui, &matricule, id, tab)?
            }
            Pending::Close => ui.hide()?,
            Pending::DeleteRevision { matricule, id, tab } => {
                self.db.delete_revision(&matricule, id)?;
                self.open_person(ui, &matricule, tab)?;
                self.search(ui)?;
                status(ui, "Révision supprimée.");
            }
            Pending::DeletePerson(m) => {
                self.db.delete_person(&m)?;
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
        let p = self.db.person(m)?;
        let rev = self.db.revisions(m)?;
        if let Some(r) = rev.first() {
            return self.load_revision(ui, m, r.id, tab);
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
        let a = self.db.load(m, id)?;
        self.set_input(ui, &a.input);
        self.active = Some(m.into());
        self.revision = Some(id);
        display(ui, &a.fiche);
        self.archive = Some(a);
        self.fresh = false;
        self.dirty = false;
        ui.set_can_save(false);
        ui.set_tab(tab);
        self.close_dialog(ui);
        self.refresh_revisions(ui)?;
        status(ui, "Révision chargée sans recalcul.");
        Ok(())
    }
    fn calculate(&mut self, ui: &App) -> Result<()> {
        self.calculate_with_identity(ui, false)
    }
    fn calculate_with_identity(&mut self, ui: &App, accepted: bool) -> Result<()> {
        let m = self
            .active
            .clone()
            .ok_or_else(|| anyhow!("Enregistrez d’abord la personne."))?;
        let p = self.db.person(&m)?;
        let mut v = self.input(ui);
        if v.person()? != p {
            if !accepted {
                self.ask(
                    ui,
                    Pending::UseCurrentIdentity,
                    "Identité historique",
                    "Utiliser les données de la personne enregistrée pour le nouveau calcul ?",
                    "Utiliser l’identité actuelle",
                );
                return Ok(());
            }
            v.set_person(&p);
            self.set_input(ui, &v);
        }
        let (input, d, result, fiche) = presentation::simulate(&v, &self.rf)?;
        let pdf = exports::pdf(&d, &result, &fiche, &self.rf)?;
        let xlsx = exports::xlsx(&d, &result, &fiche, &self.rf)?;
        display(ui, &fiche);
        self.archive = Some(Archive {
            input,
            result,
            fiche,
            pdf,
            xlsx,
        });
        self.fresh = true;
        self.dirty = true;
        ui.set_can_save(true);
        ui.set_tab(1);
        self.refresh_active(ui);
        status(ui, "Calcul effectué — Enregistrez la carrière si souhaité.");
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
        let id = self.db.save(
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
    fn export(&self, ui: &App, format: &str) -> Result<()> {
        let a = self
            .archive
            .as_ref()
            .ok_or_else(|| anyhow!("Aucun résultat à exporter."))?;
        let path = FileDialog::new()
            .set_title("Enregistrer la fiche")
            .set_file_name(format!("{}.{}", a.fiche.fichier, format))
            .add_filter(format.to_uppercase(), &[format])
            .save_file();
        if let Some(path) = path {
            ensure!(
                path.extension()
                    .is_some_and(|s| s.to_string_lossy().eq_ignore_ascii_case(format)),
                "Choisissez l'extension .{format}"
            );
            let data = if format == "pdf" { &a.pdf } else { &a.xlsx };
            atomic_write(&path, data)?;
            status(ui, "Document enregistré.");
        }
        Ok(())
    }
    fn action(&mut self, ui: &App, cmd: &str) -> Result<()> {
        // Ignore all background actions while a popup is active, including stale
        // native menu events and callbacks queued before it appeared.
        let mode = ui.get_dialog_mode();
        if !mode.is_empty() {
            return match (mode.as_str(), cmd) {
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
                        self.db.rename(m, id, ui.get_description().as_str())?;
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
                let p = self.db.create_person(&self.input(ui))?;
                let mut v = self.input(ui);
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
                    self.changed(ui);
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
            "pdf" | "xlsx" => self.export(ui, cmd)?,
            _ => {}
        }
        Ok(())
    }
}
fn atomic_write(path: &Path, data: &[u8]) -> Result<()> {
    use std::io::Write;
    let parent = path.parent().unwrap_or(Path::new("."));
    let tmp = parent.join(format!(
        ".carrieres-{}-{}.tmp",
        std::process::id(),
        chrono::Utc::now().timestamp_micros()
    ));
    let result = (|| -> Result<()> {
        let mut file = std::fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&tmp)?;
        file.write_all(data)?;
        file.sync_all()?;
        drop(file);
        std::fs::rename(&tmp, path)?;
        Ok(())
    })();
    if result.is_err() {
        let _ = std::fs::remove_file(tmp);
    }
    result
}
fn default_db() -> Result<PathBuf> {
    let root = if cfg!(windows) {
        std::env::var_os("LOCALAPPDATA").map(PathBuf::from)
    } else {
        std::env::var_os("XDG_DATA_HOME")
            .map(PathBuf::from)
            .or_else(|| std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".local/share")))
    }
    .ok_or_else(|| anyhow!("Dossier de données local introuvable."))?;
    Ok(root.join("Carrieres LU Rust").join("dossiers.sqlite3"))
}
fn connect(ui: &App, state: Rc<RefCell<State>>) {
    macro_rules! handler {
        ($name:ident, |$s:ident,$u:ident $(,$arg:ident)*| $body:block) => {{
            let state=state.clone();
            let weak=ui.as_weak();
            ui.$name(move |$($arg),*| {
                if let Some($u)=weak.upgrade() {
                    // Native focus/menu events may be reentrant. Never panic on a
                    // RefCell borrow or allow unrelated commands to change the active dossier.
                    if stringify!($name)!="on_action" && !$u.get_dialog_mode().is_empty() {return;}
                    #[allow(unused_mut)]
                    let Ok(mut $s)=state.try_borrow_mut() else {return;};
                    let result=(||->Result<()> {$body})();
                    if let Err(e)=result {error(&$u,e);}
                }
            });
        }}
    }
    handler!(on_action, |s, u, cmd| { s.action(&u, cmd.as_str()) });
    handler!(on_changed, |s, u| {
        s.changed(&u);
        Ok(())
    });
    handler!(on_status_changed, |s, u, i| {
        u.set_status_index(i);
        u.set_duration_index(0);
        s.set_groups(&u, "");
        s.set_subgroups(&u, "");
        s.changed(&u);
        Ok(())
    });
    handler!(on_group_changed, |s, u, i| {
        u.set_group_index(i);
        s.set_subgroups(&u, "");
        s.changed(&u);
        Ok(())
    });
    handler!(on_subgroup_changed, |s, u, i| {
        u.set_subgroup_index(i);
        s.sub_flags(&u);
        s.changed(&u);
        Ok(())
    });
    handler!(on_period_changed, |s, u, i, col, value| {
        if let Some(p) = s.periods.get_mut(i as usize) {
            match col {
                0 => p.employeur = value.to_string(),
                1 => p.debut = value.to_string(),
                _ => p.fin = value.to_string(),
            };
            s.changed(&u);
        }
        Ok(())
    });
    handler!(on_period_remove, |s, u, i| {
        if (i as usize) < s.periods.len() {
            s.periods.remove(i as usize);
            s.set_periods(&u);
            s.changed(&u);
        }
        Ok(())
    });
    handler!(on_revision_changed, |s, u, i| {
        if let Some(r) = s.revisions.get(i as usize) {
            let id = r.id;
            if Some(id) != s.revision {
                if let Some(m) = s.active.clone() {
                    s.request_navigation(
                        &u,
                        Pending::LoadRevision {
                            matricule: m,
                            id,
                            tab: u.get_tab(),
                        },
                    )?;
                }
            }
        }
        Ok(())
    });
    handler!(on_search, |s, u| { s.search(&u) });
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
        if !u.get_dialog_mode().is_empty() {
            return slint::CloseRequestResponse::KeepWindowShown;
        }
        if s.dirty {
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
    let buf = ui.window().take_snapshot()?;
    let mut ppm = format!("P6\n{} {}\n255\n", buf.width(), buf.height()).into_bytes();
    for px in buf.as_bytes().chunks_exact(4) {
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
    let mut initial = State::new(Db::open(Path::new(":memory:"))?)?;
    let ui = App::new()?;
    initial.reset(&ui)?;
    let state = Rc::new(RefCell::new(initial));
    connect(&ui, state.clone());
    ui.window().set_size(slint::PhysicalSize::new(1120, 800));
    ui.show()?;
    let mut v = demo();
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
        ui.set_description("Test fictif".into());
        ui.invoke_action("save-new".into());
        ensure!(
            ui.get_has_revision() && !ui.get_can_save() && ui.get_error_message().is_empty(),
            "Révision: {}",
            ui.get_error_message()
        );
        let s = state.borrow();
        let m = s.active.clone().unwrap();
        let id = s.revision.unwrap();
        ensure!(s.db.load(&m, id)?.fiche == a.fiche, "Archive différente");
        drop(s);
        std::fs::write(out.join(format!("test-{i}.pdf")), a.pdf)?;
        std::fs::write(out.join(format!("test-{i}.xlsx")), a.xlsx)?;
        if headless && i == 0 {
            for tab in 0..4 {
                ui.set_tab(tab);
                snapshot(&ui, &out.join(format!("tab-{tab}.ppm")))?;
            }
        }
        ui.invoke_action("new".into());
    }
    ui.invoke_person_open("0000000000001".into());
    ensure!(
        ui.get_saved_person() && ui.get_has_revision() && ui.get_can_export(),
        "Ouverture de la personne"
    );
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
        state.borrow().db.revisions(first)?.len() == 1
            && state.borrow().db.revisions(second)?.len() == 1,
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
        let revs = s.db.revisions(first)?;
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
            && state.borrow().db.revisions(first)?[0].description == "Révision remplacée"
            && state.borrow().db.revisions(first)?.len() == 2,
        "Remplacement confirmé"
    );
    ui.invoke_action("rename-dialog".into());
    ui.set_description("Nom modifié".into());
    ui.invoke_action("rename".into());
    ensure!(
        ui.get_dialog_mode().is_empty()
            && state.borrow().db.revisions(first)?[0].description == "Nom modifié",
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
        slint::run_event_loop()?;
    }
    std::fs::write(
        out.join("SUCCES.txt"),
        "Interface Slint, calcul, SQLite, PDF et Excel : OK\nDialogue modal, navigation bloquée, annulations et révisions : OK\n",
    )?;
    Ok(())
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
    let path = if args.first().is_some_and(|x| x == "--database") {
        PathBuf::from(args.get(1).ok_or_else(|| anyhow!("Chemin requis."))?)
    } else {
        default_db()?
    };
    let ui = App::new()?;
    let mut state = State::new(Db::open(&path)?)?;
    state.reset(&ui)?;
    state.search(&ui)?;
    connect(&ui, Rc::new(RefCell::new(state)));
    ui.run()?;
    Ok(())
}
fn main() {
    if let Err(e) = run() {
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
