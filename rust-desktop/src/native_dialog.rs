//! Native choosers can block indefinitely. Workers never borrow the UI or
//! vault. Dropping a dialog invalidates its channel, even after a new unlock.
use super::*;
use std::sync::mpsc::{self, Receiver, TryRecvError};
#[cfg(windows)]
use zeroize::Zeroizing;

#[derive(Clone, Copy)]
pub enum Choice {
    Pdf {
        employee: bool,
    },
    Backup,
    Restore,
    SaveKey,
    #[cfg(windows)]
    Print,
}
enum Reply {
    Selected(Option<PathBuf>),
    #[cfg(windows)]
    RequestKey(mpsc::Sender<Zeroizing<String>>),
}
pub struct Dialog {
    kind: Choice,
    replies: Receiver<Result<Reply>>,
    #[cfg(windows)]
    cancelled: std::sync::Arc<std::sync::atomic::AtomicBool>,
}
#[cfg(windows)]
impl Drop for Dialog {
    fn drop(&mut self) {
        self.cancelled
            .store(true, std::sync::atomic::Ordering::Release);
    }
}
impl Dialog {
    fn channel(kind: Choice) -> (Self, mpsc::Sender<Result<Reply>>) {
        let (send, replies) = mpsc::channel();
        (
            Self {
                kind,
                replies,
                #[cfg(windows)]
                cancelled: Default::default(),
            },
            send,
        )
    }
    pub fn start(kind: Choice) -> Result<Self> {
        let (task, send) = Self::channel(kind);
        #[cfg(windows)]
        let cancelled = task.cancelled.clone();
        std::thread::Builder::new()
            .name("dialogue".into())
            .spawn(move || {
                let path = match kind {
                    Choice::Pdf { employee } => FileDialog::new()
                        .set_title("Exporter un PDF non chiffré — choisissez un emplacement sûr")
                        .set_file_name(if employee {
                            "Fiche_indemnite.pdf"
                        } else {
                            "Fiche_de_traitement.pdf"
                        })
                        .add_filter("PDF", &["pdf"])
                        .save_file(),
                    Choice::Backup => FileDialog::new()
                        .set_title("Sauvegarder les dossiers enregistrés")
                        .set_file_name(format!(
                            "CarrieresLU-{}.clubak",
                            chrono::Local::now().format("%Y%m%d-%H%M%S")
                        ))
                        .add_filter("Carrières LU", &["clubak"])
                        .save_file(),
                    Choice::Restore => FileDialog::new()
                        .set_title("Restaurer une sauvegarde chiffrée")
                        .add_filter("Carrières LU", &["clubak"])
                        .pick_file(),
                    Choice::SaveKey => FileDialog::new()
                        .set_title("Conserver la clé en clair séparément de la sauvegarde")
                        .set_file_name("CarrieresLU-cle-recuperation.txt")
                        .add_filter("Texte", &["txt"])
                        .save_file(),
                    #[cfg(windows)]
                    Choice::Print => {
                        let result = windows_security::print_key(&cancelled, || {
                            let (tx, rx) = mpsc::channel();
                            send.send(Ok(Reply::RequestKey(tx))).ok()?;
                            rx.recv().ok()
                        });
                        let _ = send.send(result.map(|_| Reply::Selected(None)));
                        return;
                    }
                };
                let _ = send.send(Ok(Reply::Selected(path)));
            })?;
        Ok(task)
    }
    // Called only by the self-test, using the same channel as a real chooser.
    pub fn simulated(kind: Choice) -> (Self, impl FnOnce(PathBuf) -> bool) {
        let (task, send) = Self::channel(kind);
        (task, move |path| {
            send.send(Ok(Reply::Selected(Some(path)))).is_ok()
        })
    }
    pub fn poll(&self, _ui: &App) -> Result<Option<(Choice, Option<PathBuf>)>> {
        match self.replies.try_recv() {
            Ok(Ok(Reply::Selected(path))) => Ok(Some((self.kind, path))),
            #[cfg(windows)]
            Ok(Ok(Reply::RequestKey(sender))) => {
                ensure!(
                    matches!(self.kind, Choice::Print)
                        && _ui.get_page() == "key"
                        && !security::lock_pending(),
                    "Impression annulée."
                );
                sender
                    .send(Zeroizing::new(_ui.get_recovery().to_string()))
                    .map_err(|_| anyhow!("Impression interrompue."))?;
                Ok(None)
            }
            Ok(Err(err)) => Err(err),
            Err(TryRecvError::Disconnected) => Err(anyhow!("Dialogue interrompu.")),
            Err(TryRecvError::Empty) => Ok(None),
        }
    }
}
