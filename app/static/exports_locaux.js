"use strict";
// Aucune requête, aucun stockage navigateur dans ce module. Les seuls octets
// lus sont les documents générés par notre serveur (pas de fichier importé).
const ExportsLocaux = (() => {
  const XML_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main";
  const MAX_DOC = 2 * 1024 * 1024;
  const MAX_XML = 8 * 1024 * 1024;
  function texte(v) {
    return String(v || "").replace(/[\u0000-\u001f\u007f-\u009f\ufffe\uffff]/g, " ").trim();
  }
  function valeur(ids, n) {
    return texte(ids.employeurs[n-1]) || "Période " + n;
  }
  function verifier(bytes) {
    if (!(bytes instanceof Uint8Array) || bytes.length > MAX_DOC)
      throw new Error("Document trop volumineux.");
  }
  async function pdf(bytes, ids) {
    verifier(bytes);
    if (!window.PDFLib) throw new Error("Module PDF local indisponible.");
    const doc = await PDFLib.PDFDocument.load(bytes, {updateMetadata:false});
    const form = doc.getForm();
    const font = await doc.embedFont(PDFLib.StandardFonts.Helvetica);
    const nom = texte(ids.nom);
    if (nom) {
      const field = form.getTextField("nom");
      field.setText(nom);
      const largeur = field.acroField.getWidgets()[0].getRectangle().width;
      const taille = Math.min(11,11*(largeur-8)/Math.max(1,font.widthOfTextAtSize(nom,11)));
      if (taille<6) throw new Error("Nom trop long pour le PDF.");
      field.setFontSize(taille);
    }
    for (let i=0; i<ids.employeurs.length; i++) {
      const label = texte(ids.employeurs[i]);
      if (!label) continue;
      const field = form.getTextField("employeur_"+(i+1));
      field.setText(label);
      // Quatre lignes environ, police standard ; champ toujours éditable.
      const largeur = field.acroField.getWidgets()[0].getRectangle().width - 4;
      const hauteur = field.acroField.getWidgets()[0].getRectangle().height - 4;
      const mots = label.split(/\s+/);
      let taille = 9;
      for (; taille >= 6; taille--) {
        let lignes = 1, ligne = "";
        for (const mot of mots) {
          if (font.widthOfTextAtSize(mot,taille)>largeur) {
            lignes=Infinity; break;
          }
          if (font.widthOfTextAtSize((ligne+" "+mot).trim(),taille)>largeur) {
            lignes++; ligne=mot;
          } else ligne=(ligne+" "+mot).trim();
        }
        if (lignes*taille*1.25 <= hauteur) break;
      }
      if (taille<6) throw new Error("Un libellé d'employeur est trop long pour le PDF. Abrégez-le ou complétez le champ après téléchargement.");
      field.setFontSize(taille);
    }
    form.updateFieldAppearances(font);
    return doc.save({useObjectStreams:false, updateFieldAppearances:false});
  }
  function xlsx(bytes, ids) {
    verifier(bytes);
    if (!window.fflate) throw new Error("Module Excel local indisponible.");
    let total = 0;
    const fichiers = fflate.unzipSync(bytes, {filter: info => {
      total += info.originalSize;
      if (total > MAX_XML || info.originalSize > MAX_XML) throw new Error("Classeur trop volumineux.");
      return true;
    }});
    const chemin = "xl/worksheets/sheet1.xml";
    if (!fichiers[chemin]) throw new Error("Feuille Excel introuvable.");
    const doc = new DOMParser().parseFromString(fflate.strFromU8(fichiers[chemin]), "application/xml");
    if (doc.querySelector("parsererror") || doc.documentElement.namespaceURI !== XML_NS)
      throw new Error("Feuille Excel invalide.");
    const cellules = [...doc.getElementsByTagNameNS(XML_NS,"c")];
    const trouve = adresse => cellules.find(c=>c.getAttribute("r")===adresse);
    function remplacer(cellule, contenu) {
      if (!cellule || cellule.getAttribute("t") !== "inlineStr")
        throw new Error("Cellule de personnalisation introuvable.");
      const t = cellule.getElementsByTagNameNS(XML_NS,"t")[0];
      if (!t) throw new Error("Cellule de texte introuvable.");
      t.textContent = contenu;
      t.setAttributeNS("http://www.w3.org/XML/1998/namespace","xml:space","preserve");
    }
    if (texte(ids.nom)) remplacer(trouve("I3"),texte(ids.nom));
    const correspondances = new Map();
    for (const c of cellules) {
      if (!/^B[0-9]+$/.test(c.getAttribute("r")||"")) continue;
      const t = c.getElementsByTagNameNS(XML_NS,"t")[0];
      const match = t && /^Période ([1-9][0-9]*)$/.exec(t.textContent);
      if (match) {
        const n = Number(match[1]);
        if (correspondances.has(n)) throw new Error("Période ambiguë.");
        correspondances.set(n,c);
      }
    }
    for (let i=0;i<ids.employeurs.length;i++) {
      if (!texte(ids.employeurs[i])) continue;
      const cellule=correspondances.get(i+1);
      remplacer(cellule,valeur(ids,i+1));
      // Adapter la hauteur à la longueur du libellé local (comme côté serveur).
      const row=cellule.parentElement;
      const hauteur=Math.max(Number(row.getAttribute("ht"))||17,
        15*Math.ceil(valeur(ids,i+1).length/29));
      row.setAttribute("ht",String(hauteur));
      row.setAttribute("customHeight","1");
    }
    fichiers[chemin] = fflate.strToU8(new XMLSerializer().serializeToString(doc));
    return fflate.zipSync(fichiers,{level:6});
  }
  return Object.freeze({pdf,xlsx,texte,valeur});
})();
