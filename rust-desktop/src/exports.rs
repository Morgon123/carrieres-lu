//! Offline document generators, using only the computed data and archived fiche.
use crate::{engine::*, presentation::*};
use anyhow::Result;
use rust_xlsxwriter::{Color, ExcelDateTime, Format, FormatAlign, FormatBorder, Url, Workbook};
fn cell(v: &serde_json::Value) -> String {
    v.as_str()
        .map(str::to_owned)
        .unwrap_or_else(|| v.to_string())
}
fn excel_date(s: &str) -> Option<ExcelDateTime> {
    let d = parse_date(s).ok()?;
    ExcelDateTime::parse_from_str(&d.to_string()).ok()
}
pub fn xlsx(d: &Dossier, r: &Career, f: &Fiche, rf: &Ref) -> Result<Vec<u8>> {
    let mut book = Workbook::new();
    let ws = book.add_worksheet();
    ws.set_name(title(d))?;
    ws.set_paper_size(9)
        .set_print_fit_to_pages(1, 0)
        .set_portrait()
        .set_screen_gridlines(false);
    let normal = Format::new()
        .set_border(FormatBorder::Thin)
        .set_text_wrap()
        .set_align(FormatAlign::VerticalCenter);
    let bold = normal.clone().set_bold();
    let heading = bold.clone().set_background_color(Color::RGB(0xDCE6F1));
    let warn = Format::new()
        .set_font_color(Color::RGB(0x8B2525))
        .set_background_color(Color::RGB(0xFDF0EE))
        .set_text_wrap();
    let date = normal.clone().set_num_format("dd/mm/yyyy");
    for (col, w) in [24.0, 12.0, 15.0, 12.0, 14.0, 15.0, 9.0, 40.0]
        .into_iter()
        .enumerate()
    {
        ws.set_column_width(col as u16, w)?;
    }
    ws.merge_range(0, 0, 0, 7, &title(d).to_uppercase(), &heading)?;
    ws.merge_range(1, 0, 1, 7, WARNING, &warn)?;
    ws.set_row_height(1, 58)?;
    let sg = rf.subgroup(&d.sous_groupe_id)?;
    let rows = [
        ("Nom et prénom", d.nom.clone()),
        ("Date de naissance", fr(d.naissance)),
        ("55 ans", fr(add_months(first(d.naissance), 661)?)),
        (entry(d), fr(d.nomination_provisoire)),
        (start(d), fr(r.nomination_definitive)),
        (
            if d.employee() {
                "Groupe d’indemnité"
            } else {
                "Groupe de traitement"
            },
            format!("{} - {}", sg["groupe"], sg["libelle"]),
        ),
        ("Départ fictif", fr(r.debut_fictif)),
        (
            "Grade de computation",
            rf.careers[&r.carriere_id]["grade_computation"].clone(),
        ),
    ];
    let mut row = 2;
    for (a, b) in rows {
        ws.write_string_with_format(row, 0, a, &heading)?;
        ws.merge_range(row, 1, row, 7, &b, &normal)?;
        row += 1;
    }
    row += 1;
    ws.merge_range(row, 0, row, 7, "Périodes computables", &heading)?;
    row += 1;
    for (i, h) in [
        "Employeur",
        "Début",
        "Début retenu",
        "Fin",
        "Fin retenue",
        "Années",
        "Mois",
    ]
    .iter()
    .enumerate()
    {
        ws.write_string_with_format(row, i as u16, *h, &heading)?;
    }
    row += 1;
    for p in &f.retenues {
        for (i, v) in p.iter().enumerate() {
            let s = cell(v);
            if (1..=4).contains(&i) {
                if let Some(dt) = excel_date(&s) {
                    ws.write_datetime_with_format(row, i as u16, dt, &date)?;
                }
            } else if let Some(n) = v.as_i64() {
                ws.write_number_with_format(row, i as u16, n as f64, &normal)?;
            } else {
                ws.write_string_with_format(row, i as u16, &s, &normal)?;
            }
        }
        ws.set_row_height(row, 32)?;
        row += 1;
    }
    ws.write_string_with_format(row, 0, "Total", &heading)?;
    ws.write_number_with_format(row, 5, (r.bonification_mois / 12) as f64, &heading)?;
    ws.write_number_with_format(row, 6, (r.bonification_mois % 12) as f64, &heading)?;
    row += 2;
    let heads = [
        "Date",
        "Gr./Éch.",
        "Échéance",
        "Points",
        "Primes",
        "Remarques",
    ];
    for (i, h) in heads.iter().enumerate() {
        ws.write_string_with_format(row, i as u16, *h, &heading)?;
    }
    ws.set_repeat_rows(row, row)?;
    row += 1;
    let tw = Format::new().set_text_wrap().set_border(FormatBorder::Thin);
    for l in &f.lignes {
        let fmt = if l[0].is_empty() { &tw } else { &bold };
        for (i, s) in l.iter().enumerate() {
            let col = i as u16;
            if i == 5 {
                ws.merge_range(row, 5, row, 7, s, fmt)?;
            } else if (i == 0 || i == 2) && !s.is_empty() {
                if let Some(dt) = excel_date(s) {
                    ws.write_datetime_with_format(row, col, dt, &date)?;
                }
            } else if (i == 3 || i == 4) && !s.is_empty() {
                ws.write_number_with_format(row, col, s.parse::<f64>()?, fmt)?;
            } else {
                ws.write_string_with_format(row, col, s, fmt)?;
            }
        }
        ws.set_row_height(row, if l[5].chars().count() > 80 { 45 } else { 24 })?;
        row += 1;
    }
    ws.merge_range(row, 0, row, 7, end(d, r), &bold)?;
    row += 1;
    ws.merge_range(row, 0, row, 7, WARNING, &warn)?;
    ws.set_row_height(row, 58)?;
    let ws = book.add_worksheet();
    ws.set_name("Conditions")?;
    ws.set_paper_size(9)
        .set_print_fit_to_pages(1, 0)
        .set_screen_gridlines(false);
    ws.set_column_width(0, 50)?;
    ws.set_column_width(1, 24)?;
    ws.set_column_width(2, 24)?;
    ws.merge_range(0, 0, 0, 2, "CONDITIONS ET HYPOTHÈSES", &heading)?;
    ws.merge_range(1, 0, 1, 2, WARNING, &warn)?;
    ws.set_row_height(1, 65)?;
    ws.merge_range(
        2,
        0,
        2,
        2,
        &format!(
            "Durée : {} mois — réduction : {} mois.",
            d.duree_service, d.reduction
        ),
        &normal,
    )?;
    let mut rr = 4;
    for (col, s) in ["Condition", "Date saisie", "Date d’effet"]
        .iter()
        .enumerate()
    {
        ws.write_string_with_format(rr, col as u16, *s, &heading)?;
    }
    rr += 1;
    for (a, b) in [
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
        ws.write_string_with_format(rr, 0, a, &normal)?;
        if let Some(b) = b {
            ws.write_string_with_format(rr, 1, fr(b), &normal)?;
            ws.write_string_with_format(rr, 2, fr(report(b)?), &normal)?;
        }
        rr += 1;
    }
    if d.examen_non_reussi {
        ws.merge_range(
            rr,
            0,
            rr,
            2,
            "Examen déclaré non réussi / non présenté.",
            &normal,
        )?;
        rr += 1;
    }
    if let Some(c) = &f.conditions_structure {
        for s in c.hypotheses.iter().chain(&c.notes) {
            ws.merge_range(rr, 0, rr, 2, s, &normal)?;
            ws.set_row_height(rr, 44)?;
            rr += 1;
        }
        ws.merge_range(rr, 0, rr, 2, "BASES LÉGALES", &heading)?;
        rr += 1;
        ws.merge_range(rr, 0, rr, 2, &c.introduction, &normal)?;
        ws.set_row_height(rr, 48)?;
        rr += 1;
        for rubric in &c.rubriques {
            ws.merge_range(rr, 0, rr, 2, &rubric.titre, &heading)?;
            rr += 1;
            for link in &rubric.references {
                ws.merge_range(rr, 0, rr, 2, &link.libelle, &normal)?;
                if legal_url(&link.url) {
                    ws.write_url(rr, 0, Url::new(&link.url).set_text(&link.libelle))?;
                }
                ws.set_row_height(rr, 36)?;
                rr += 1;
            }
            if !rubric.note.is_empty() {
                ws.merge_range(rr, 0, rr, 2, &rubric.note, &normal)?;
                ws.set_row_height(rr, 48)?;
                rr += 1;
            }
        }
    }
    Ok(book.save_to_buffer()?)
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
    fn ensure(&mut self, h: f32) {
        if self.y - h < 40.0 {
            self.pages.push(Page::default());
            self.y = 805.0;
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
        let mut result = b"%PDF-1.4\n%\xE2\xE3\xCF\xD3\n".to_vec();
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
pub fn pdf(d: &Dossier, r: &Career, f: &Fiche, rf: &Ref) -> Result<Vec<u8>> {
    let mut p = Pdf::new();
    let dark = "0.08 0.16 0.22";
    let muted = "0.25 0.34 0.4";
    let red = "0.55 0.12 0.12";
    p.paragraph(&title(d).to_uppercase(), true, 16.0, dark, None);
    p.paragraph(&d.nom, true, 13.0, dark, None);
    p.paragraph(WARNING, true, 9.0, red, None);
    let sg = rf.subgroup(&d.sous_groupe_id)?;
    p.paragraph(&format!("Date de naissance : {}   |   55 ans : {}\n{} : {}   |   {} : {}\nGroupe : {} — {}\nGrade de computation : {}   |   Départ fictif : {}",fr(d.naissance),fr(add_months(first(d.naissance),661)?),entry(d),fr(d.nomination_provisoire),start(d),fr(r.nomination_definitive),sg["groupe"],sg["libelle"],rf.careers[&r.carriere_id]["grade_computation"],fr(r.debut_fictif)),false,10.0,dark,None);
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
    for row in &f.lignes {
        if p.y < 112.0 {
            p.ensure(120.0);
            p.table(&headers, &widths, true);
        }
        p.table(row, &widths, !row[0].is_empty());
    }
    p.y -= 12.0;
    p.paragraph(end(d, r), true, 10.0, dark, None);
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
        p.paragraph("Bases légales", true, 13.0, dark, None);
        p.paragraph(&c.introduction, false, 10.0, muted, None);
        for r in &c.rubriques {
            p.paragraph(&r.titre, true, 11.0, dark, None);
            for l in &r.references {
                p.paragraph(&l.libelle, false, 10.0, "0.12 0.36 0.46", Some(&l.url));
            }
            if !r.note.is_empty() {
                p.paragraph(&r.note, false, 10.0, muted, None);
            }
        }
    }
    p.paragraph(WARNING, true, 9.0, red, None);
    Ok(p.finish())
}
