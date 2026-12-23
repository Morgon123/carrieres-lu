//! One local override per legal document. Every archived fiche keeps the
//! original catalogue address as its key, even when a link is edited.
use crate::engine::rows;
use anyhow::{ensure, Result};
use std::collections::BTreeMap;

pub struct Source {
    pub title: String,
    pub original: String,
    pub current: String,
}

pub struct LegalLinks {
    pub sources: Vec<Source>,
}

pub fn title(id: &str, fallback: &str) -> String {
    [
        ("ENS_", "Loi du 26.07.2023 — Enseignement musical"),
        ("F_", "RGD du 28.07.2017 — Fonctionnaires"),
        ("EC_", "RGD du 28.07.2017 — Employés"),
        ("L1985_", "Loi du 24.12.1985 — Statut général"),
        (
            "R20170814_",
            "RGD du 14.08.2017 — Réduction du service provisoire",
        ),
        ("CIRC", "Circulaire n° 3757"),
    ]
    .iter()
    .find(|(prefix, _)| id.starts_with(prefix))
    .map(|(_, label)| *label)
    .unwrap_or(fallback)
    .to_owned()
}

pub fn legal_url(s: &str) -> bool {
    url::Url::parse(s).is_ok_and(|u| {
        u.scheme() == "https"
            && matches!(
                u.host_str(),
                Some("data.legilux.public.lu" | "legilux.public.lu" | "maint.gouvernement.lu")
            )
            && u.username().is_empty()
            && u.password().is_none()
            && u.port_or_known_default() == Some(443)
            && !s.chars().any(|c| c.is_control() || c.is_whitespace())
    })
}
pub fn checked_address(value: &str) -> Result<String> {
    let value = value.trim();
    ensure!(value.len() <= 2048 && value.starts_with("https://") &&
        !value.contains('\\') && legal_url(value),
        "Utilisez une adresse HTTPS de Legilux ou de maint.gouvernement.lu (2 048 caractères maximum).");
    Ok(url::Url::parse(value)?.to_string())
}

impl LegalLinks {
    pub fn catalogue() -> Result<Self> {
        let mut sources: Vec<Source> = vec![];
        for r in rows("references_legales.csv")? {
            let url = &r["url"];
            if !sources.iter().any(|s| &s.original == url) && legal_url(url) {
                sources.push(Source {
                    title: title(&r["id"], &r["intitule"]),
                    original: url.clone(),
                    current: url.clone(),
                });
            }
        }
        Ok(Self { sources })
    }
    pub fn resolve(&self, original: &str) -> Option<&str> {
        self.sources
            .iter()
            .find(|s| s.original == original)
            .map(|s| s.current.as_str())
            .filter(|u| legal_url(u))
    }
    pub fn from_json(bytes: &[u8]) -> Result<Self> {
        let saved: BTreeMap<String, String> = serde_json::from_slice(bytes)?;
        let mut links = Self::catalogue()?;
        for source in &mut links.sources {
            if let Some(value) = saved.get(&source.original) {
                source.current = checked_address(value)?;
            }
        }
        Ok(links)
    }
    pub fn to_json(&self) -> Result<Vec<u8>> {
        let mut saved = BTreeMap::new();
        for s in &self.sources {
            if s.current != s.original {
                saved.insert(&s.original, checked_address(&s.current)?);
            }
        }
        Ok(serde_json::to_vec_pretty(&saved)?)
    }
}
