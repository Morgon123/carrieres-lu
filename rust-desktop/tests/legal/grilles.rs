// Grilles transcrites indépendamment du catalogue de l'application.
// Fonctionnaires : RGD 28.07.2017, consolidation 01.08.2026, annexe B, p. 38.
// Employés : RGD 28.07.2017, consolidation 01.08.2026, annexe I, p. 23.
// Enseignement : loi 26.07.2023, annexe I, p. 38, texte publié.
pub fn general(grade: &str) -> &'static [i32] {
    match grade {
        "2" => &[124, 130, 136, 142, 148, 154, 160, 166, 172],
        "3" => &[132, 139, 146, 153, 160, 167, 174, 181, 188, 195, 202],
        "4" => &[144, 152, 160, 168, 176, 184, 192, 200, 208, 216, 224],
        "5" => &[163, 172, 181, 190, 199, 208, 217, 226, 235, 244, 253],
        "6" => &[171, 180, 189, 198, 207, 216, 225, 234, 243, 252, 261, 270],
        "7" => &[176, 185, 194, 203, 212, 221, 230, 239, 248, 257, 266, 272],
        "7bis" => &[
            200, 210, 220, 230, 240, 250, 260, 270, 280, 290, 300, 310, 320,
        ],
        "8" => &[203, 212, 221, 230, 239, 248, 257, 266, 275, 287, 299, 311],
        "8bis" => &[
            226, 236, 246, 256, 266, 276, 286, 296, 306, 316, 326, 336, 348,
        ],
        "9" => &[218, 230, 242, 254, 266, 278, 290, 302, 314, 326, 338],
        "10" => &[242, 254, 266, 278, 290, 302, 314, 326, 338, 350, 362],
        "11" => &[266, 278, 290, 302, 314, 326, 338, 350, 365, 380, 395],
        "12" => &[290, 305, 320, 340, 360, 380, 395, 410, 425],
        "13" => &[320, 340, 360, 380, 395, 410, 425, 440, 455, 470],
        "14" => &[360, 380, 395, 410, 425, 440, 455, 470, 485, 500],
        "15" => &[380, 395, 410, 425, 440, 455, 470, 485, 500, 515, 530],
        "16" => &[410, 425, 440, 455, 470, 485, 500, 515, 530, 545, 560],
        _ => panic!("Grade non transcrit : {grade}"),
    }
}

// Tous les grades effectivement utilisés par les sous-groupes enseignement
// sont identiques à general; le tableau I contient aussi d'autres grades
// qui ne font pas partie de ces quatre carrières.
pub fn teaching(grade: &str) -> &'static [i32] {
    match grade {
        "7" => &[176, 185, 194, 203, 212, 221, 230, 239, 248, 257, 266, 272],
        "8" => &[203, 212, 221, 230, 239, 248, 257, 266, 275, 287, 299, 311],
        "9" => &[218, 230, 242, 254, 266, 278, 290, 302, 314, 326, 338],
        "10" => &[242, 254, 266, 278, 290, 302, 314, 326, 338, 350, 362],
        "11" => &[266, 278, 290, 302, 314, 326, 338, 350, 365, 380, 395],
        "12" => &[290, 305, 320, 340, 360, 380, 395, 410, 425],
        "13" => &[320, 340, 360, 380, 395, 410, 425, 440, 455, 470],
        "14" => &[360, 380, 395, 410, 425, 440, 455, 470, 485, 500],
        "15" => &[380, 395, 410, 425, 440, 455, 470, 485, 500, 515, 530],
        "16" => &[410, 425, 440, 455, 470, 485, 500, 515, 530, 545, 560],
        _ => panic!("Grade enseignement non transcrit : {grade}"),
    }
}

// Particularités prévues par les textes, et non lues dans echelons.csv.
pub fn expected(career: &str, grade: &str, music: bool) -> Vec<i32> {
    let mut result = if music {
        teaching(grade)
    } else {
        general(grade)
    }
    .to_vec();
    match (career, grade) {
        ("C1", "6") => result.push(279), // RGD F, annexe B2
        ("C2", "6") => result.push(275),
        ("C2bis_TRANSPORT", "7") => result.extend([284, 293, 304]), // art. 12(5)1°
        ("C2bis_TRANSPORT", "8") => result.extend([320, 332]),
        ("C2bis_TRANSPORT", "8bis") => *result.last_mut().unwrap() = 339,
        ("E_B1", "12") => result.push(435), // RGD E, art. 45; loi musique art. 95(6)
        ("E_C1", "6") => result.push(279),  // RGD E, annexe I
        ("E_C1", "7bis") => *result.last_mut().unwrap() = 317,
        ("E_C2", "5") => result.push(259), // RGD E, art. 47
        _ => (),
    }
    result
}

// Structures des carrières dans les articles 12 (F), 43-47 (E), 37 et 95 (musique).
// Liste indépendante du catalogue pour que toute addition ou suppression exige une revue.
pub const CAREERS: &[(&str, &[&str], &[&str])] = &[
    (
        "A1",
        &["12", "13", "14", "15", "16"],
        &[
            "A1_ADMIN",
            "A1_SCI_TECH",
            "A1_EDU_PSYCHO",
            "A1_ENSEIGNEMENT",
        ],
    ),
    (
        "A2",
        &["10", "11", "12", "13", "14"],
        &["A2_ADMIN", "A2_SCI_TECH", "A2_EDU_PSYCHO"],
    ),
    (
        "B1",
        &["7", "8", "9", "10", "11", "12", "13"],
        &["B1_ADMIN", "B1_TECH", "B1_EDU_PSYCHO"],
    ),
    (
        "C1",
        &["4", "5", "6", "7bis", "8bis"],
        &["C1_ADMIN", "C1_TECH"],
    ),
    ("C2", &["2", "3", "4", "5", "6"], &["C2_ADMIN", "C2_TECH"]),
    (
        "C2bis_TRANSPORT",
        &["3", "5", "6", "7", "7bis", "8", "8bis"],
        &["C2bis_TRANSPORT"],
    ),
    (
        "C2bis_MUNICIPAL",
        &["3", "5", "6", "7", "7bis"],
        &["C2bis_MUNICIPAL"],
    ),
    (
        "E_A1",
        &["12", "13", "14", "15"],
        &[
            "E_A1_ADMIN",
            "E_A1_SCI_TECH",
            "E_A1_EDU_PSYCHO",
            "E_A1_ENSEIGNEMENT",
        ],
    ),
    (
        "E_A2",
        &["10", "11", "12", "13"],
        &[
            "E_A2_ADMIN",
            "E_A2_SCI_TECH",
            "E_A2_EDU_PSYCHO",
            "E_A2_ENSEIGNEMENT",
        ],
    ),
    (
        "E_B1",
        &["7", "8", "9", "10", "11", "12"],
        &[
            "E_B1_ADMIN",
            "E_B1_TECH",
            "E_B1_EDU_PSYCHO",
            "E_B1_ENSEIGNEMENT",
        ],
    ),
    (
        "E_C1",
        &["4", "5", "6", "7bis"],
        &["E_C1_ADMIN", "E_C1_TECH", "E_C1_EDU_PSYCHO"],
    ),
    (
        "E_C2",
        &["2", "3", "4", "5"],
        &["E_C2_ADMIN", "E_C2_TECH", "E_C2_EDU_PSYCHO"],
    ),
];
