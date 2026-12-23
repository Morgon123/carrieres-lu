use super::*;
use carrieres_lu_rust::vault::{self, Sealed};
use native_dialog::{Choice, Dialog};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::time::{Duration, Instant};
use zeroize::Zeroizing;

const TIMEOUTS: [i32; 6] = [1, 5, 10, 15, 30, 60];
#[derive(Serialize, Deserialize)]
struct Draft {
    input: Input,
    active: Option<String>,
    revision: Option<i64>,
    archive: Option<Archive>,
    fresh: bool,
    dirty: bool,
    tab: i32,
}
pub(super) struct Security {
    dir: PathBuf,
    timer: slint::Timer,
    dialog: Option<Dialog>,
    timeout: Duration,
    last: Instant,
    failures: u32,
    next_try: Instant,
    pending: Option<Zeroizing<String>>,
    draft: Option<Sealed>,
    unsaved: bool,
    clipboard: Option<([u8; 32], Instant)>,
}
impl Security {
    pub fn new(dir: PathBuf) -> Self {
        Self {
            dir,
            timer: slint::Timer::default(),
            dialog: None,
            timeout: Duration::from_secs(900),
            last: Instant::now(),
            failures: 0,
            next_try: Instant::now(),
            pending: None,
            draft: None,
            unsaved: false,
            clipboard: None,
        }
    }
    #[cfg(windows)]
    pub fn foreground_input(&mut self) {
        if self.dialog.is_none() && self.last.elapsed() < self.timeout {
            self.activity();
        }
    }
    pub fn activity(&mut self) {
        self.last = Instant::now();
    }
    pub fn unsaved(&self) -> bool {
        self.unsaved
    }
    fn clear_clipboard(&mut self) {
        if let Some((hash, _)) = self.clipboard.take() {
            if let Ok(mut c) = arboard::Clipboard::new() {
                if let Ok(text) = c.get_text() {
                    let text = Zeroizing::new(text);
                    if <[u8; 32]>::from(Sha256::digest(text.as_bytes())) == hash {
                        let _ = c.clear();
                    }
                }
            }
        }
    }
    fn attempt<T>(&mut self, f: impl FnOnce() -> Result<T>) -> Result<T> {
        let wait = self.next_try.saturating_duration_since(Instant::now());
        ensure!(
            wait.is_zero(),
            "Nouvelle tentative possible dans {} s.",
            wait.as_secs() + 1
        );
        let result = f();
        if result.is_err() {
            self.failures = self.failures.saturating_add(1);
            if self.failures >= 3 {
                self.next_try = Instant::now()
                    + Duration::from_secs((1u64 << (self.failures - 3).min(6)).min(60));
            }
        } else {
            self.failures = 0;
        }
        result
    }
}
impl Drop for Security {
    fn drop(&mut self) {
        self.clear_clipboard();
    }
}
fn clear_secrets(ui: &App) {
    ui.set_credential(ss(""));
    ui.set_password(ss(""));
    ui.set_repeated(ss(""));
    ui.set_reveal(false);
    ui.set_acknowledged(false);
    ui.set_by_key(false);
    ui.set_recovery(ss(""));
    ui.set_strength(ss(
        "Au moins 12 caractères. Préférez plusieurs mots sans rapport.",
    ));
    ui.set_security_error(ss(""));
    ui.set_notice(ss(""));
}
fn page(ui: &App, name: &str) {
    clear_secrets(ui);
    ui.set_page(ss(name));
}
fn new_password(ui: &App) -> Result<Zeroizing<String>> {
    let password = Zeroizing::new(ui.get_password().to_string());
    vault::check_password(&password)?;
    ensure!(
        password.as_str() == ui.get_repeated().as_str(),
        "Les mots de passe ne correspondent pas."
    );
    Ok(password)
}
impl State {
    pub(super) fn go_home(&mut self, ui: &App) -> Result<()> {
        self.dismiss_chooser(ui);
        page(ui, "home");
        self.session = None;
        self.security.pending = None;
        self.security.clear_clipboard();
        ui.set_can_print(cfg!(windows));
        ui.set_unlocked(false);
        ui.set_quick(false);
        ui.set_vault_exists(Vault::exists(&self.security.dir));
        ui.set_can_create(false);
        if !ui.get_vault_exists() {
            match Vault::check_new(&self.security.dir) {
                Ok(()) => ui.set_can_create(true),
                Err(e) => ui.set_security_error(ss(storage_message(&e))),
            }
        }
        ui.set_people(model(vec![]));
        ui.set_link_items(model(vec![]));
        ui.set_search_m(ss(""));
        ui.set_search_n(ss(""));
        ui.set_search_p(ss(""));
        ui.set_description(ss(""));
        ui.set_dialog_message(ss(""));
        ui.set_dialog_title(ss(""));
        ui.set_dialog_confirm_label(ss(""));
        self.reset(ui)?;
        if self.security.unsaved {
            ui.set_notice(ss("Modifications en attente. Déverrouillez pour les retrouver avant de fermer l’application."));
        }
        Ok(())
    }
    fn lock(&mut self, ui: &App) -> Result<()> {
        if let Some(v) = self.session.as_ref() {
            let draft = Draft {
                input: self.input(ui),
                active: self.active.take(),
                revision: self.revision.take(),
                archive: self.archive.take(),
                fresh: self.fresh,
                dirty: self.dirty,
                tab: ui.get_tab(),
            };
            let sealed = serde_json::to_vec(&draft)
                .map(Zeroizing::new)
                .map_err(anyhow::Error::from)
                .and_then(|b| v.seal_draft(&b));
            self.security.unsaved = self.dirty && sealed.is_ok();
            self.security.draft = sealed.ok();
            self.go_home(ui)?;
            if self.security.draft.is_none() {
                ui.set_notice(ss(
                    "Verrouillage effectué. Impossible de conserver la saisie non enregistrée.",
                ));
            }
        } else if !ui.get_quick() {
            self.go_home(ui)?;
        }
        Ok(())
    }
    fn enter(&mut self, ui: &App, v: Vault) -> Result<()> {
        self.security.timeout = Duration::from_secs(v.db.minutes()? as u64 * 60);
        let draft = self
            .security
            .draft
            .take()
            .map(|d| -> Result<Draft> { Ok(serde_json::from_slice(&v.read_draft(&d)?)?) });
        self.security.unsaved = false;
        self.session = Some(v);
        self.security.pending = None;
        self.security.activity();
        ui.set_unlocked(true);
        ui.set_quick(false);
        ui.set_vault_exists(true);
        self.reset(ui)?;
        page(ui, "");
        match draft {
            Some(Ok(d)) => {
                self.active = d.active;
                self.revision = d.revision;
                self.dirty = d.dirty;
                self.fresh = d.fresh;
                self.set_input(ui, &d.input);
                self.archive = d.archive;
                if let Some(a) = self.archive.as_ref() {
                    display(ui, &a.fiche, &self.links);
                }
                ui.set_can_save(self.fresh);
                self.refresh_revisions(ui)?;
                ui.set_tab(d.tab);
                self.search(ui)?;
                status(ui, "Dossiers déverrouillés.");
            }
            Some(Err(_)) => status(
                ui,
                "Le coffre a changé. La saisie temporaire est indisponible.",
            ),
            None => status(ui, "Dossiers chiffrés. Verrouillage automatique activé."),
        }
        Ok(())
    }
    fn submit_access(&mut self, ui: &App) -> Result<()> {
        let cred = Zeroizing::new(ui.get_credential().to_string());
        let dir = self.security.dir.clone();
        let current = ui.get_page();
        match current.as_str() {
            "home" if ui.get_vault_exists() => {
                let v = self.security.attempt(|| Vault::unlock(&dir, &cred))?;
                self.enter(ui, v)?;
            }
            "setup" | "renew" => {
                let secret = if current == "setup" {
                    ensure!(
                        self.session.is_none() && !Vault::exists(&dir),
                        "Un coffre existe déjà."
                    );
                    Vault::check_new(&dir)?;
                    new_password(ui)?
                } else {
                    let v = self.session.as_ref().context("Coffre verrouillé.")?;
                    self.security.attempt(|| v.authenticate(&cred))?;
                    cred
                };
                let code = vault::recovery_code()?;
                self.security.pending = Some(secret);
                page(ui, "key");
                ui.set_recovery(ss(code.as_str()));
            }
            "key" => {
                ensure!(
                    ui.get_acknowledged(),
                    "Confirmez la conservation de la clé."
                );
                let p = self.security.pending.as_ref().context("Session expirée.")?;
                let code = ui.get_recovery();
                if let Some(v) = self.session.as_mut() {
                    v.renew(p, code.as_str())?;
                    self.security.pending = None;
                    page(ui, "");
                    status(
                        ui,
                        "Clé de récupération renouvelée. Créez une nouvelle sauvegarde.",
                    );
                } else {
                    self.enter(ui, Vault::create(&dir, p, code.as_str())?)?;
                }
            }
            "recover" => {
                ensure!(self.session.is_none(), "Un coffre est déjà ouvert.");
                let pw = new_password(ui)?;
                let v = self.security.attempt(|| Vault::recover(&dir, &cred, &pw))?;
                self.enter(ui, v)?;
                status(
                    ui,
                    "Mot de passe réinitialisé. Pensez à renouveler la clé et à sauvegarder.",
                );
            }
            "change" => {
                let pw = new_password(ui)?;
                let v = self.session.as_mut().context("Coffre verrouillé.")?;
                self.security.attempt(|| v.change_password(&cred, &pw))?;
                page(ui, "");
                status(ui, "Mot de passe modifié. Créez une nouvelle sauvegarde.");
            }
            "settings" => {
                let minutes = *TIMEOUTS
                    .get(ui.get_timeout_index() as usize)
                    .context("Sélectionnez un délai.")?;
                self.db()?.set_minutes(minutes)?;
                self.security.timeout = Duration::from_secs(minutes as u64 * 60);
                page(ui, "");
                status(ui, "Délai de verrouillage enregistré.");
            }
            "restore" => {
                ensure!(
                    self.session.is_none() || ui.get_acknowledged(),
                    "Confirmez le remplacement."
                );
                ensure!(
                    !self.dirty,
                    "Enregistrez ou abandonnez d’abord les modifications."
                );
                self.choose(ui, Choice::Restore)?;
            }
            _ => {}
        }
        Ok(())
    }
    fn edit_links(&self, ui: &App) {
        page(ui, "links");
        ui.set_link_items(model(
            self.links
                .sources
                .iter()
                .map(|s| LinkRow {
                    title: ss(&s.title),
                    url: ss(&s.current),
                    original: ss(&s.original),
                    error: ss(""),
                })
                .collect(),
        ));
        if self.links_fallback {
            ui.set_security_error(ss("Fichier local illisible. Les liens par défaut sont affichés. Enregistrer remplacera le fichier."));
        }
    }
    fn save_links(&mut self, ui: &App) -> Result<()> {
        let items = ui.get_link_items();
        let mut next = LegalLinks::catalogue()?;
        ensure!(
            items.row_count() == next.sources.len(),
            "Liste des sources incomplète."
        );
        let mut valid = true;
        for (i, s) in next.sources.iter_mut().enumerate() {
            let mut row = items.row_data(i).context("Adresse manquante.")?;
            match links::checked_address(row.url.as_str()) {
                Ok(address) => s.current = address,
                Err(err) => {
                    row.error = ss(err.to_string());
                    items.set_row_data(i, row);
                    valid = false;
                }
            }
        }
        ensure!(
            valid,
            "Corrigez les adresses signalées avant d’enregistrer."
        );
        let file = &self.links_file;
        std::fs::create_dir_all(
            file.parent()
                .context("Dossier des paramètres introuvable.")?,
        )
        .context("Impossible de créer le dossier des paramètres.")?;
        atomic_write(file, &next.to_json()?)
            .context("Impossible d’enregistrer les liens. Vérifiez les droits d’écriture.")?;
        self.links = next;
        self.links_fallback = false;
        if let Some(a) = &self.archive {
            ui.set_conditions(model(conditions_rows(&a.fiche, &self.links)));
        }
        Ok(())
    }
    fn security_command(&mut self, ui: &App, cmd: &str) -> Result<()> {
        let current = ui.get_page();
        if self.security.dialog.is_some() && cmd != "lock" {
            return Ok(());
        }
        self.security.activity();
        ui.set_security_error(ss(""));
        match cmd {
            "submit" => self.submit_access(ui)?,
            "links" if current == "home" || current.is_empty() => self.edit_links(ui),
            "links-save" | "links-cancel" if current == "links" => {
                let save = cmd == "links-save";
                if save {
                    self.save_links(ui)?;
                }
                ui.set_link_items(model(vec![]));
                if ui.get_quick() || self.session.is_some() {
                    page(ui, "");
                    if save {
                        status(ui, "Liens des bases légales enregistrés.");
                    }
                } else {
                    self.go_home(ui)?;
                    if save {
                        ui.set_notice(ss("Liens des bases légales enregistrés."));
                    }
                }
            }
            "privacy" if current == "home" || current.is_empty() => page(ui, "privacy"),
            "privacy-back" if current == "privacy" => {
                if self.session.is_some() || ui.get_quick() {
                    page(ui, "");
                } else {
                    self.go_home(ui)?;
                }
            }
            "cancel" => {
                self.security.pending = None;
                self.security.clear_clipboard();
                if self.session.is_some() {
                    page(ui, "");
                } else {
                    self.go_home(ui)?;
                }
            }
            "quick" if current == "home" && self.session.is_none() => {
                page(ui, "");
                ui.set_quick(true);
                self.reset(ui)?;
            }
            "home" if ui.get_quick() => self.request_navigation(ui, Pending::Home)?,
            "setup" if current == "home" && ui.get_can_create() => page(ui, "setup"),
            "recover" if current == "home" && ui.get_vault_exists() => page(ui, "recover"),
            "restore"
                if (current == "home" && !ui.get_vault_exists())
                    || (current.is_empty() && self.session.is_some()) =>
            {
                ensure!(
                    !self.dirty,
                    "Enregistrez ou abandonnez les modifications avant la restauration."
                );
                page(ui, "restore");
            }
            "lock" => self.lock(ui)?,
            "settings" | "change" | "renew" if current.is_empty() && self.session.is_some() => {
                let minutes = self.db()?.minutes()?;
                ui.set_timeout_index(
                    TIMEOUTS.iter().position(|n| *n == minutes).unwrap_or(3) as i32
                );
                page(ui, cmd);
            }
            "backup" if current.is_empty() && self.session.is_some() => {
                self.choose(ui, Choice::Backup)?;
            }
            "copy" | "save-key" | "print"
                if current == "key" && self.security.pending.is_some() =>
            {
                let code = ui.get_recovery();
                match cmd {
                    "copy" => {
                        arboard::Clipboard::new()?.set_text(code.as_str())?;
                        self.security.clipboard =
                            Some((Sha256::digest(code.as_bytes()).into(), Instant::now()));
                        ui.set_notice(ss("Clé copiée. Le presse-papiers sera vidé après 45 secondes si la clé y figure toujours."));
                    }
                    "save-key" => self.choose(ui, Choice::SaveKey)?,
                    #[cfg(windows)]
                    "print" => self.choose(ui, Choice::Print)?,
                    _ => {}
                }
            }
            _ => {}
        }
        Ok(())
    }
    pub(super) fn start_export(&mut self, ui: &App) -> Result<()> {
        let a = self
            .archive
            .as_ref()
            .context("Aucun résultat à exporter.")?;
        let employee = a.input.statut == "EMPLOYE";
        self.choose(ui, Choice::Pdf { employee })
    }
    fn choose(&mut self, ui: &App, kind: Choice) -> Result<()> {
        ensure!(
            self.security.dialog.is_none(),
            "Un dialogue est déjà ouvert."
        );
        self.security.dialog = Some(Dialog::start(kind)?);
        ui.set_dialog_busy(true);
        Ok(())
    }
    fn dismiss_chooser(&mut self, ui: &App) {
        self.security.dialog = None;
        ui.set_dialog_busy(false);
    }
    fn poll_chooser(&mut self, ui: &App) -> Result<()> {
        let Some(dialog) = &self.security.dialog else {
            return Ok(());
        };
        let response = dialog.poll(ui);
        if matches!(response, Ok(None)) {
            return Ok(());
        }
        self.dismiss_chooser(ui);
        let Some((kind, Some(path))) = response? else {
            ui.set_credential(ss(""));
            return Ok(());
        };
        ensure!(!lock_pending(), "Session verrouillée.");
        match kind {
            Choice::Pdf { .. } => {
                ui.set_status_message(ss(""));
                ensure!(
                    path.extension()
                        .is_some_and(|s| s.eq_ignore_ascii_case("pdf")),
                    "Choisissez l’extension .pdf"
                );
                let a = self
                    .archive
                    .as_ref()
                    .context("Aucun résultat à exporter.")?;
                let data = exports::export_with_links(a, &self.rf, &self.links)?;
                exports::save_pdf(&path, &data, lock_pending)?;
                status(
                    ui,
                    "PDF enregistré en clair. Réservez-le aux destinataires autorisés.",
                );
            }
            Choice::Backup => {
                self.session
                    .as_ref()
                    .context("Dossiers verrouillés.")?
                    .backup(&path)?;
                status(
                    ui,
                    "Sauvegarde chiffrée terminée. Seules les données enregistrées sont incluses.",
                );
            }
            Choice::SaveKey => {
                ensure!(
                    ui.get_page() == "key" && self.security.pending.is_some(),
                    "Session expirée."
                );
                ensure!(
                    path.extension()
                        .is_some_and(|s| s.eq_ignore_ascii_case("txt")),
                    "Choisissez un fichier .txt."
                );
                let code = ui.get_recovery();
                let text=Zeroizing::new(format!("Carrières LU — Clé de récupération personnelle\r\n{code}\r\nConservez cette clé séparément de vos dossiers et sauvegardes.\r\n"));
                atomic_write(&path, text.as_bytes())?;
                ui.set_notice(ss(
                    "Clé enregistrée en clair. Conservez le fichier en lieu sûr.",
                ));
            }
            Choice::Restore => {
                ensure!(
                    ui.get_page() == "restore"
                        && !self.dirty
                        && (self.session.is_none() || ui.get_acknowledged()),
                    "Restauration annulée."
                );
                let dir = self.security.dir.clone();
                let cred = Zeroizing::new(ui.get_credential().to_string());
                ui.set_credential(ss(""));
                let by_key = ui.get_by_key();
                let existing = self.session.as_ref();
                let previous = self
                    .security
                    .attempt(|| Vault::restore(&dir, &path, &cred, by_key, existing))?;
                let old = existing.map(Vault::database_path);
                self.security.draft = None;
                self.security.unsaved = false;
                self.go_home(ui)?;
                if let Some(old) = old {
                    let _ = std::fs::remove_file(old);
                }
                let msg = match previous {
                    Some(path) => format!(
                        "Restauration réussie. Copie de sécurité dans {}",
                        path.display()
                    ),
                    None => "Restauration réussie. Utilisez les accès de la sauvegarde.".to_owned(),
                };
                if by_key {
                    page(ui, "recover");
                    ui.set_credential(ss(cred.as_str()));
                }
                ui.set_notice(ss(msg));
            }
            #[cfg(windows)]
            Choice::Print => unreachable!(),
        }
        Ok(())
    }
    pub(super) fn tick(&mut self, ui: &App, force: bool) -> Result<()> {
        if self
            .security
            .clipboard
            .is_some_and(|(_, at)| at.elapsed() >= Duration::from_secs(45))
        {
            self.security.clear_clipboard();
        }
        if force && ui.get_quick() {
            self.dismiss_chooser(ui);
            return Ok(());
        }
        if !ui.get_quick()
            && (force
                || (self.security.last.elapsed() >= self.security.timeout
                    && (self.session.is_some()
                        || ui.get_page() != "home"
                        || !ui.get_credential().is_empty())))
        {
            self.lock(ui)?;
            self.security.activity();
        } else if let Err(e) = self.poll_chooser(ui) {
            if ui.get_page().is_empty() {
                return Err(e);
            }
            ui.set_security_error(ss(storage_message(&e)));
            ui.set_credential(ss(""));
        }
        Ok(())
    }
}
pub(super) fn lock_pending() -> bool {
    #[cfg(windows)]
    {
        windows_security::pending()
    }
    #[cfg(not(windows))]
    {
        false
    }
}
pub(super) fn connect_security(ui: &App, state: Rc<RefCell<State>>) {
    let weak = ui.as_weak();
    ui.on_password_edited(move || {
        if let Some(ui) = weak.upgrade() {
            let p = ui.get_password();
            let n = p.trim().chars().count();
            let varied = p.chars().collect::<std::collections::HashSet<_>>().len() >= 8;
            ui.set_strength(ss(if n < 12 {
                "Trop court • 12 caractères minimum"
            } else if !varied {
                "Faible • variez les caractères ou les mots"
            } else if n < 18 {
                "Longueur correcte • une phrase plus longue est préférable"
            } else {
                "Bonne longueur • utilisez une phrase unique"
            }));
        }
    });
    let weak = ui.as_weak();
    let actions = state.clone();
    ui.on_security(move |cmd| {
        let Some(ui) = weak.upgrade() else { return };
        let Ok(mut s) = actions.try_borrow_mut() else {
            return;
        };
        if lock_pending() || !ui.get_dialog_mode().is_empty() {
            return;
        }
        if let Err(e) = s.security_command(&ui, cmd.as_str()) {
            if ui.get_page().is_empty() {
                error(&ui, e);
            } else {
                ui.set_security_error(ss(storage_message(&e)));
                ui.set_credential(ss(""));
            }
        }
    });
    let owner = Rc::downgrade(&state);
    let weak = ui.as_weak();
    state.borrow().security.timer.start(
        slint::TimerMode::Repeated,
        Duration::from_millis(250),
        move || {
            let Some(ui) = weak.upgrade() else { return };
            let Some(state) = owner.upgrade() else { return };
            let Ok(mut s) = state.try_borrow_mut() else {
                return;
            };
            #[cfg(windows)]
            let force = windows_security::poll(&mut s.security);
            #[cfg(not(windows))]
            let force = false;
            if let Err(e) = s.tick(&ui, force) {
                error(&ui, e);
            }
        },
    );
}
// Only used by the self-test in a fresh temporary directory.
pub(super) const TEST_PASSWORD: &str = "phrase de démonstration temporaire";
pub(super) fn test_export(s: &mut State, ui: &App, path: PathBuf) -> Result<()> {
    let (dialog, reply) = Dialog::simulated(Choice::Pdf {
        employee: ui.get_status_index() == 1,
    });
    s.security.dialog = Some(dialog);
    ui.set_dialog_busy(true);
    ensure!(reply(path.clone()), "Dialogue interrompu.");
    s.tick(ui, false)?;
    ensure!(!ui.get_dialog_busy() && path.exists(), "PDF manquant.");
    Ok(())
}
pub(super) fn self_test(
    ui: &App,
    state: &Rc<RefCell<State>>,
    out: &Path,
    headless: bool,
) -> Result<()> {
    let action = |cmd: &str| ui.invoke_security(ss(cmd));
    let snap = |name: &str| -> Result<()> {
        if headless {
            snapshot(ui, &out.join(format!("{name}.ppm")))?;
        }
        Ok(())
    };
    let password = TEST_PASSWORD;
    let next = "nouveau secret de test";
    snap("accueil")?;
    // The test state uses an isolated, initially empty temporary directory.
    let dir = state.borrow().security.dir.clone();
    std::fs::create_dir(&dir)?;
    std::fs::write(dir.join("test.db"), b"fictif")?;
    state.borrow_mut().go_home(ui)?;
    ensure!(
        !ui.get_can_create() && ui.get_security_error().contains("acces.json"),
        "Fichier d’accès manquant non signalé."
    );
    snap("acces-manquant")?;
    action("setup");
    ensure!(
        ui.get_page() == "home",
        "Création autorisée malgré une base existante."
    );
    std::fs::remove_file(dir.join("test.db"))?;
    std::fs::remove_dir(&dir)?;
    state.borrow_mut().go_home(ui)?;
    ensure!(
        ui.get_can_create(),
        "Création indisponible sur installation vierge."
    );
    action("privacy");
    ensure!(ui.get_page() == "privacy", "Notice inaccessible.");
    snap("confidentialite")?;
    action("privacy-back");
    ensure!(ui.get_page() == "home", "Retour impossible.");
    action("quick");
    state.borrow_mut().set_input(ui, &demo());
    ui.set_surname(ss(""));
    ui.set_firstname(ss(""));
    ui.set_matricule(ss(""));
    ui.invoke_action(ss("calculate"));
    ensure!(
        ui.get_quick()
            && ui.get_can_export()
            && !ui.get_can_save()
            && ui.get_resume().starts_with("Simulation rapide")
            && !state.borrow().security.dir.exists(),
        "Simulation rapide indisponible."
    );
    ui.invoke_action(ss("save-person"));
    ensure!(!ui.get_saved_person(), "Enregistrement non autorisé.");
    snap("simulation")?;
    action("privacy");
    action("privacy-back");
    ensure!(ui.get_quick() && ui.get_can_export(), "Simulation perdue.");
    let pdf = out.join("simulation.pdf");
    test_export(&mut state.borrow_mut(), ui, pdf.clone())?;
    let expected = std::fs::read(&pdf)?;
    std::fs::write(&pdf, b"Version precedente")?;
    test_export(&mut state.borrow_mut(), ui, pdf.clone())?;
    ensure!(std::fs::read(pdf)? == expected, "PDF non remplacé.");
    action("home");
    ui.invoke_action(ss("dialog-confirm"));
    action("setup");
    ui.set_password(ss(password));
    ui.set_repeated(ss(password));
    ui.invoke_password_edited();
    snap("creation")?;
    action("submit");
    ensure!(ui.get_page() == "key", "Clé non générée.");
    let code = ui.get_recovery();
    snap("cle-fictive")?;
    ui.set_acknowledged(true);
    action("submit");
    ensure!(
        ui.get_unlocked(),
        "Création impossible. {}",
        ui.get_security_error()
    );
    action("change");
    ui.set_password(ss(next));
    ui.set_repeated(ss(next));
    ui.set_credential(ss(password));
    action("submit");
    ensure!(
        ui.get_page().is_empty(),
        "Modification impossible. {}",
        ui.get_security_error()
    );
    action("settings");
    ui.set_timeout_index(0);
    action("submit");
    ui.set_surname(ss("Champ temporaire"));
    ui.invoke_changed(ss("surname"));
    let late = out.join("annule.clubak");
    let (dialog, reply) = Dialog::simulated(Choice::Backup);
    state.borrow_mut().security.dialog = Some(dialog);
    ui.set_dialog_busy(true);
    snap("dialogue-natif")?;
    action("change");
    ensure!(ui.get_page().is_empty(), "Commande concurrente acceptée.");
    ensure!(reply(late.clone()), "Réponse perdue.");
    {
        let mut s = state.borrow_mut();
        s.security.last = Instant::now() - Duration::from_secs(61);
        s.tick(ui, false)?;
    }
    ensure!(
        !ui.get_unlocked()
            && state.borrow().session.is_none()
            && ui.get_surname().is_empty()
            && ui.get_people().row_count() == 0,
        "Verrouillage incomplet"
    );
    ensure!(
        !ui.get_dialog_busy() && !late.exists(),
        "Sauvegarde après expiration."
    );
    snap("verrouillage")?;
    ui.set_credential(ss(password));
    action("submit");
    ensure!(
        !ui.get_unlocked() && !ui.get_security_error().is_empty(),
        "Ancien mot de passe accepté."
    );
    action("recover");
    ui.set_credential(code);
    ui.set_password(ss(password));
    ui.set_repeated(ss(password));
    action("submit");
    ensure!(
        ui.get_surname() == "Champ temporaire" && ui.get_unlocked(),
        "Récupération du brouillon impossible. {}",
        ui.get_security_error()
    );
    action("renew");
    ui.set_credential(ss(password));
    action("submit");
    let (dialog, reply) = Dialog::simulated(Choice::SaveKey);
    state.borrow_mut().security.dialog = Some(dialog);
    ui.set_dialog_busy(true);
    state.borrow_mut().tick(ui, true)?;
    ensure!(
        ui.get_recovery().is_empty() && !ui.get_unlocked(),
        "Clé encore visible."
    );
    ui.set_credential(ss(password));
    action("submit");
    ensure!(
        !reply(out.join("annule.txt")),
        "Réponse tardive acceptée après déverrouillage."
    );
    action("renew");
    ui.set_credential(ss(password));
    action("submit");
    ui.set_acknowledged(true);
    action("submit");
    ensure!(ui.get_page().is_empty(), "Renouvellement impossible.");
    #[cfg(windows)]
    if !headless {
        let listener = windows_security::Listener::install()?;
        let (dialog, reply) = Dialog::simulated(Choice::Restore);
        state.borrow_mut().security.dialog = Some(dialog);
        ui.set_dialog_busy(true);
        listener.simulate_lock();
        let mut s = state.borrow_mut();
        let requested = windows_security::poll(&mut s.security);
        ensure!(requested, "Notification Windows non reçue.");
        s.tick(ui, requested)?;
        ensure!(
            !ui.get_unlocked() && !ui.get_dialog_busy() && !reply(late),
            "Verrouillage Windows non appliqué."
        );
        drop(s);
        ui.set_credential(ss(password));
        action("submit");
    }
    action("privacy");
    ensure!(
        ui.get_page() == "privacy",
        "Notice inaccessible depuis les dossiers."
    );
    action("lock");
    action("privacy-back");
    ensure!(
        !ui.get_unlocked() && ui.get_page() == "home",
        "Retour après verrouillage."
    );
    ui.set_credential(ss(password));
    action("submit");
    ensure!(ui.get_unlocked(), "Déverrouillage impossible.");
    state.borrow_mut().reset(ui)?;
    std::fs::write(out.join("SECURITE.txt"),"Simulation rapide, notice, SQLCipher, verrouillage pendant un dialogue, réponses tardives, brouillon chiffré, mot de passe et récupération OK\n")?;
    Ok(())
}
