//! Offline PDF generation, using only the computed data and archived fiche.
use crate::{engine::*, links::LegalLinks, presentation::*};
use anyhow::Result;

/// Publish only a complete PDF, at the exact path confirmed by the save dialog.
pub fn save_pdf(path: &std::path::Path, data: &[u8], locked: impl Fn() -> bool) -> Result<()> {
    use std::{fs, io::Write};
    anyhow::ensure!(!locked(), "Session verrouillée.");
    if let Ok(info) = fs::symlink_metadata(path) {
        anyhow::ensure!(info.is_file(), "Choisissez un fichier PDF ordinaire.");
        anyhow::ensure!(
            !info.permissions().readonly(),
            "Ce PDF est en lecture seule. Choisissez un autre nom ou un autre dossier."
        );
    }
    let dir = path.parent().unwrap_or_else(|| std::path::Path::new("."));
    // On Windows a normal file avoids publishing FILE_ATTRIBUTE_TEMPORARY
    // when renaming through std instead of tempfile's MoveFileExW wrapper.
    #[cfg(windows)]
    let mut tmp = tempfile::Builder::new().make_in(dir, |p| fs::File::create_new(p))?;
    #[cfg(not(windows))]
    let mut tmp = tempfile::NamedTempFile::new_in(dir)?;
    tmp.write_all(data)?;
    tmp.as_file().sync_all()?;
    // Close the writer before replacement. std::fs::rename also tries
    // FileRenameInfoEx on Windows when a viewer holds a shared handle.
    // Never remove or truncate the destination first.
    let mut ready = tmp.into_temp_path();
    anyhow::ensure!(!locked(), "Session verrouillée.");
    #[cfg(not(windows))]
    fs::rename(&ready, path)?;
    #[cfg(windows)]
    {
        let mut delays = [20, 40, 80].into_iter();
        while let Err(e) = fs::rename(&ready, path) {
            // Access denied, sharing violation or lock violation. A preview
            // handler may briefly keep the file open after the dialog closes.
            if !matches!(e.raw_os_error(), Some(5 | 32 | 33)) {
                return Err(e.into());
            }
            let Some(ms) = delays.next() else {
                anyhow::bail!("Impossible d’enregistrer le PDF. Fermez le document et son aperçu, puis réessayez. Vérifiez les droits d’écriture ou choisissez un autre nom.");
            };
            std::thread::sleep(std::time::Duration::from_millis(ms));
            anyhow::ensure!(!locked(), "Session verrouillée.");
        }
    }
    ready.disable_cleanup(true);
    Ok(())
}

fn cell(v: &serde_json::Value) -> String {
    v.as_str()
        .map(str::to_owned)
        .unwrap_or_else(|| v.to_string())
}
// PDF 1.4 with standard Helvetica fonts, WinAnsi encoding, paginated tables
// and HTTPS URI annotations. No editable fields or external resources.
fn literal(s: &str) -> String {
    let mut out = String::from("(");
    for c in s.chars() {
        let b = match c {
            '€' => 128,
            '‚' => 130,
            'ƒ' => 131,
            '„' => 132,
            '…' => 133,
            '†' => 134,
            '‡' => 135,
            'ˆ' => 136,
            '‰' => 137,
            'Š' => 138,
            '‹' => 139,
            'Œ' => 140,
            'Ž' => 142,
            '‘' => 145,
            '’' => 146,
            '“' => 147,
            '”' => 148,
            '•' => 149,
            '–' => 150,
            '—' => 151,
            '˜' => 152,
            '™' => 153,
            'š' => 154,
            '›' => 155,
            'œ' => 156,
            'ž' => 158,
            'Ÿ' => 159,
            c if (c as u32) <= 255 => c as u8,
            _ => b'?',
        };
        if (32..127).contains(&b) && !matches!(b, b'(' | b')' | b'\\') {
            out.push(b as char);
        } else {
            out.push_str(&format!("\\{:03o}", b));
        }
    }
    out.push(')');
    out
}
fn wrap(s: &str, max: usize) -> Vec<String> {
    let mut out = vec![];
    for paragraph in s.split('\n') {
        let mut line = String::new();
        for word in paragraph.split_whitespace() {
            let len = word.chars().count();
            if line.chars().count() + 1 + len > max && !line.is_empty() {
                out.push(std::mem::take(&mut line));
            }
            if len > max {
                let mut chars = word.chars();
                loop {
                    let piece: String = chars.by_ref().take(max).collect();
                    if piece.is_empty() {
                        break;
                    }
                    if piece.chars().count() == max {
                        out.push(piece);
                    } else {
                        line = piece;
                        break;
                    }
                }
            } else {
                if !line.is_empty() {
                    line.push(' ');
                }
                line.push_str(word);
            }
        }
        out.push(line);
    }
    if out.is_empty() {
        out.push(String::new());
    }
    out
}
#[derive(Default)]
struct Page {
    content: String,
    links: Vec<(f32, f32, f32, String)>,
}
struct Pdf {
    pages: Vec<Page>,
    y: f32,
}
impl Pdf {
    fn new() -> Self {
        Self {
            pages: vec![Page::default()],
            y: 805.0,
        }
    }
    fn page(&mut self) -> &mut Page {
        self.pages.last_mut().unwrap()
    }
    fn new_page(&mut self) {
        self.pages.push(Page::default());
        self.y = 805.0;
    }
    fn ensure(&mut self, h: f32) {
        if self.y - h < 40.0 {
            self.new_page();
        }
    }
    fn draw(&mut self, x: f32, y: f32, s: &str, bold: bool, size: f32, color: &str) {
        self.page().content.push_str(&format!(
            "BT /F{} {size} Tf {color} rg 1 0 0 1 {x} {y} Tm {} Tj ET\n",
            if bold { 2 } else { 1 },
            literal(s)
        ));
    }
    fn paragraph(&mut self, s: &str, bold: bool, size: f32, color: &str, url: Option<&str>) {
        let max = (520.0 / (size * 0.56)) as usize;
        for line in wrap(s, max) {
            self.ensure(size + 5.0);
            let y = self.y;
            self.draw(38.0, y, &line, bold, size, color);
            if let Some(url) = url.filter(|u| legal_url(u)) {
                let x2 = (38.0 + line.chars().count() as f32 * size * 0.56).min(557.0);
                self.page()
                    .links
                    .push((y - 2.0, y + size, x2, url.to_owned()));
            }
            self.y -= size + 4.0;
        }
        self.y -= 3.0;
    }
    fn table(&mut self, values: &[String], widths: &[f32], bold: bool) {
        let size = 9.0;
        let lines: Vec<_> = values
            .iter()
            .zip(widths)
            .map(|(s, w)| wrap(s, ((w - 8.0) / (size * 0.56)) as usize))
            .collect();
        let height = (lines.iter().map(Vec::len).max().unwrap_or(1) as f32 * 12.0 + 6.0).max(19.0);
        self.ensure(height);
        let y = self.y;
        let mut x = 38.0;
        for (w, ls) in widths.iter().zip(lines) {
            self.page().content.push_str(&format!(
                "0.65 G 0.4 w {x} {} {w} {height} re S\n",
                y - height
            ));
            for (i, line) in ls.iter().enumerate() {
                self.draw(
                    x + 4.0,
                    y - 12.0 - i as f32 * 12.0,
                    line,
                    bold,
                    size,
                    "0.08 0.16 0.22",
                );
            }
            x += w;
        }
        self.y -= height;
    }
    fn finish(mut self) -> Vec<u8> {
        let total = self.pages.len();
        for (i, p) in self.pages.iter_mut().enumerate() {
            p.content.push_str(&format!("BT /F1 8 Tf 0.3 0.3 0.3 rg 1 0 0 1 38 22 Tm {} Tj ET\n",literal(&format!("Carrières LU — Simulation non officielle — 01/08/2026                                        Page {} / {}",i+1,total))));
        }
        let mut objects:Vec<Vec<u8>>=vec![b"<< /Type /Catalog /Pages 2 0 R >>".to_vec(),vec![],b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>".to_vec(),b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>".to_vec()];
        let mut kids = vec![];
        for p in self.pages {
            let page = objects.len() + 1;
            objects.push(vec![]);
            kids.push(format!("{page} 0 R"));
            let stream = objects.len() + 1;
            objects.push(
                format!(
                    "<< /Length {} >>\nstream\n{}endstream",
                    p.content.len(),
                    p.content
                )
                .into_bytes(),
            );
            let mut annotations = vec![];
            for (y1, y2, x2, url) in p.links {
                let id = objects.len() + 1;
                annotations.push(format!("{id} 0 R"));
                objects.push(format!("<< /Type /Annot /Subtype /Link /Rect [38 {y1} {x2} {y2}] /Border [0 0 0] /A << /S /URI /URI {} >> >>",literal(&url)).into_bytes());
            }
            objects[page-1]=format!("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {stream} 0 R /Annots [{}] >>",annotations.join(" ")).into_bytes();
        }
        objects[1] = format!(
            "<< /Type /Pages /Count {} /Kids [{}] >>",
            kids.len(),
            kids.join(" ")
        )
        .into_bytes();
        let mut result = PDF_HEADER.to_vec();
        let mut offsets = vec![];
        for (i, obj) in objects.iter().enumerate() {
            offsets.push(result.len());
            result.extend(format!("{} 0 obj\n", i + 1).bytes());
            result.extend(obj);
            result.extend(b"\nendobj\n");
        }
        let pos = result.len();
        result.extend(format!("xref\n0 {}\n0000000000 65535 f \n", offsets.len() + 1).bytes());
        for n in offsets {
            result.extend(format!("{n:010} 00000 n \n").bytes());
        }
        result.extend(
            format!(
                "trailer\n<< /Size {} /Root 1 0 R >>\nstartxref\n{pos}\n%%EOF\n",
                objects.len() + 1
            )
            .bytes(),
        );
        result
    }
}
const PDF_HEADER: &[u8] = b"%PDF-1.4\n%\xE2\xE3\xCF\xD3\n%Carrieres-LU-layout-2\n";

/// Render only the selected snapshot's visible data. Archived PDF bytes may
/// contain metadata or attachments and must never be copied into an export.
pub fn export_pdf(a: &crate::database::Archive, rf: &Ref) -> Result<Vec<u8>> {
    export_with_links(a, rf, &LegalLinks::catalogue()?)
}
pub fn export_with_links(
    a: &crate::database::Archive,
    rf: &Ref,
    links: &LegalLinks,
) -> Result<Vec<u8>> {
    anyhow::ensure!(
        a.fiche.conditions_structure.is_some(),
        "Cette révision ne contient pas les conditions nécessaires à l’export."
    );
    let (_, d) = validate(&a.input, rf)?;
    render(&d, &a.result, &a.fiche, rf, links)
}

pub fn pdf(d: &Dossier, r: &Career, f: &Fiche, rf: &Ref) -> Result<Vec<u8>> {
    render(d, r, f, rf, &LegalLinks::catalogue()?)
}
fn render(d: &Dossier, r: &Career, f: &Fiche, rf: &Ref, links: &LegalLinks) -> Result<Vec<u8>> {
    let mut p = Pdf::new();
    let dark = "0.08 0.16 0.22";
    let muted = "0.25 0.34 0.4";
    let red = "0.55 0.12 0.12";
    p.paragraph(&title(d).to_uppercase(), true, 16.0, dark, None);
    p.paragraph(&d.nom, true, 13.0, dark, None);
    p.paragraph(WARNING, true, 9.0, red, None);
    let sg = rf.subgroup(&d.sous_groupe_id)?;
    let grade = rf
        .careers
        .get(&r.carriere_id)
        .and_then(|c| c.get("grade_computation"))
        .ok_or_else(|| anyhow::anyhow!("Carrière absente du catalogue."))?;
    p.paragraph(&format!("Date de naissance : {}   |   55 ans : {}\n{} : {}   |   {} : {}\nGroupe : {} — {}\nGrade de computation : {}   |   Départ fictif : {}",fr(d.naissance),fr(add_months(first(d.naissance),661)?),entry(d),fr(d.nomination_provisoire),start(d),fr(r.nomination_definitive),sg["groupe"],sg["libelle"],grade,fr(r.debut_fictif)),false,10.0,dark,None);
    p.paragraph("Périodes computables", true, 12.0, dark, None);
    let widths = [125.0, 82.0, 82.0, 82.0, 82.0, 35.0, 30.0];
    let headers = [
        "Employeur",
        "Début",
        "Début retenu",
        "Fin",
        "Fin retenue",
        "A",
        "M",
    ]
    .map(str::to_owned);
    p.table(&headers, &widths, true);
    for row in &f.retenues {
        if p.y < 90.0 {
            p.ensure(100.0);
            p.table(&headers, &widths, true);
        }
        p.table(&row.iter().map(cell).collect::<Vec<_>>(), &widths, false);
    }
    p.y -= 14.0;
    p.paragraph(
        &format!(
            "Total : {} a. {} m.",
            r.bonification_mois / 12,
            r.bonification_mois % 12
        ),
        true,
        11.0,
        dark,
        None,
    );
    let widths = [78.0, 52.0, 78.0, 50.0, 48.0, 212.0];
    let headers = [
        "Date",
        "Gr./Éch.",
        "Échéance",
        "Points",
        "Primes",
        "Remarques",
    ]
    .map(str::to_owned);
    p.table(&headers, &widths, true);
    for row in career_lines(f) {
        if p.y < 112.0 {
            p.ensure(120.0);
            p.table(&headers, &widths, true);
        }
        p.table(&row, &widths, row.first().is_some_and(|v| !v.is_empty()));
    }
    p.y -= 12.0;
    p.paragraph(end(d, r), true, 10.0, dark, None);
    p.new_page();
    p.paragraph("Conditions et hypothèses", true, 13.0, dark, None);
    p.paragraph(
        &format!(
            "Durée : {} mois — réduction : {} mois.",
            d.duree_service, d.reduction
        ),
        false,
        10.0,
        dark,
        None,
    );
    for (label, value) in [
        (
            if d.employee() {
                "Examen de carrière"
            } else {
                "Examen de promotion"
            },
            d.examen,
        ),
        (
            if management(&d.sous_groupe_id) {
                "Cycle de management public"
            } else {
                "Formation 12 jours"
            },
            d.formation_12,
        ),
        ("Formation 30 jours", d.formation_30),
        ("Deuxième examen", d.examen_2),
    ] {
        p.paragraph(
            &format!(
                "{label} : {}",
                if let Some(v) = value {
                    format!("{} — effet {}", fr(v), fr(report(v)?))
                } else {
                    "Non renseigné".into()
                }
            ),
            false,
            10.0,
            dark,
            None,
        );
    }
    if d.examen_non_reussi {
        p.paragraph(
            "Examen déclaré non réussi / non présenté.",
            false,
            10.0,
            dark,
            None,
        );
    }
    if let Some(c) = &f.conditions_structure {
        for n in c.hypotheses.iter().chain(&c.notes) {
            p.paragraph(n, false, 10.0, muted, None);
        }
        p.new_page();
        p.paragraph("Bases légales", true, 13.0, dark, None);
        p.paragraph(&c.introduction, false, 10.0, muted, None);
        for r in &c.rubriques {
            p.paragraph(&r.titre, true, 11.0, dark, None);
            for l in &r.references {
                p.paragraph(
                    &l.libelle,
                    false,
                    10.0,
                    "0.12 0.36 0.46",
                    links.resolve(&l.url),
                );
            }
            if !r.note.is_empty() {
                p.paragraph(&r.note, false, 10.0, muted, None);
            }
        }
    }
    p.paragraph(WARNING, true, 9.0, red, None);
    Ok(p.finish())
}

#[cfg(test)]
mod file_tests {
    use super::*;
    use std::{cell::Cell, fs, io::Read};

    #[test]
    fn replace_pdf_while_a_shared_reader_is_open() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let path = dir.path().join("Fiche déjà enregistrée.PDF");
        save_pdf(&path, b"previous document with a long tail", || false)?;
        let mut reader = fs::File::open(&path)?;
        save_pdf(&path, b"new", || false)?;
        assert_eq!(fs::read(&path)?, b"new");
        let mut previous = String::new();
        reader.read_to_string(&mut previous)?;
        assert_eq!(previous, "previous document with a long tail");
        drop(reader);
        save_pdf(&path, b"another version", || false)?;
        assert_eq!(fs::read(&path)?, b"another version");
        assert_eq!(fs::read_dir(dir.path())?.count(), 1);
        Ok(())
    }

    #[test]
    fn locked_session_and_read_only_pdf_keep_original() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let path = dir.path().join("existing.pdf");
        fs::write(&path, b"original")?;
        let pending = Cell::new(false);
        assert!(save_pdf(&path, b"pending", || pending.replace(true)).is_err());
        assert_eq!(fs::read(&path)?, b"original");
        let original = fs::metadata(&path)?.permissions();
        let mut readonly = original.clone();
        readonly.set_readonly(true);
        fs::set_permissions(&path, readonly)?;
        let error = save_pdf(&path, b"denied", || false).unwrap_err();
        fs::set_permissions(&path, original)?;
        assert!(error.to_string().contains("lecture seule"));
        assert_eq!(fs::read(&path)?, b"original");
        assert_eq!(fs::read_dir(dir.path())?.count(), 1);
        Ok(())
    }

    #[cfg(windows)]
    #[test]
    fn exclusive_windows_lock_keeps_original_until_retry() -> Result<()> {
        use std::os::windows::fs::OpenOptionsExt;
        let dir = tempfile::tempdir()?;
        let path = dir.path().join("locked.pdf");
        fs::write(&path, b"original")?;
        let lock = fs::OpenOptions::new()
            .read(true)
            .share_mode(0)
            .open(&path)?;
        let error = save_pdf(&path, b"replacement", || false).unwrap_err();
        assert!(error.to_string().contains("Fermez le document"));
        drop(lock);
        assert_eq!(fs::read(&path)?, b"original");
        assert_eq!(fs::read_dir(dir.path())?.count(), 1);
        save_pdf(&path, b"replacement", || false)?;
        assert_eq!(fs::read(&path)?, b"replacement");
        Ok(())
    }
}
