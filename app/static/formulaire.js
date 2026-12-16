"use strict";
const $ = id => document.getElementById(id);
function initialiserFormulaire(identifiants = null) {
const groupe = $("groupe"), sous = $("sous_groupe_id"), statut = $("statut");
const estEmploye = () => statut.value === "EMPLOYE";
const option36 = $("duree_service").querySelector('option[value="36"]');
const optionC2bis = groupe.querySelector('option[value="C2bis"]');
const allOptions = [...sous.querySelectorAll("optgroup")].map(node => node.cloneNode(true));

function synchroniserGroupes() {
  const ancienne = sous.value;
  sous.replaceChildren(new Option("Sélectionner", ""));
  for (const opt of allOptions) {
    if (opt.dataset.groupe === groupe.value && opt.dataset.statut === statut.value) sous.append(opt.cloneNode(true));
  }
  if ([...sous.options].some(o => o.value === ancienne)) sous.value = ancienne;
  else sous.value = "";
  sous.disabled = !groupe.value;
  synchroniserExamens();
}
function synchroniserExamens() {
  const premier = !["A1", "A2", ""].includes(groupe.value) && sous.value !== "E_B1_ENSEIGNEMENT";
  const second = !estEmploye() && sous.value === "C2bis_TRANSPORT";
  const formation12 = !estEmploye() || groupe.value === "B1";
  $("champ_formation_12").hidden = !formation12;
  $("champ_formation_12").querySelector("input").disabled = !formation12;
  $("premier_examen").hidden = !premier;
  $("examen_non_reussi").disabled = !premier;
  $("examen").disabled = !premier || $("examen_non_reussi").checked;
  $("deuxieme_examen").hidden = !second;
  $("examen_2").disabled = !second;
  $("label_formation_12").textContent = groupe.value === "A1" && !estEmploye() && sous.value !== "A1_ENSEIGNEMENT" ?
    "Accomplissement du cycle de management public" : "Accomplissement des 12 jours de formation continue";
}
function synchroniserStatut() {
  const employe = estEmploye();
  if (employe && groupe.value === "C2bis") groupe.value = "";
  optionC2bis.hidden = employe;
  optionC2bis.disabled = employe;
  option36.hidden = employe;
  option36.disabled = employe;
  if (employe) $("duree_service").value = "24";
  const labels = {
    label_groupe: ["Groupe de traitement", "Groupe d’indemnité"],
    label_sous_groupe: ["Sous-groupe de traitement", "Sous-groupe d’indemnité"],
    label_periode: ["Service provisoire", "Période d’initiation"],
    label_entree: ["Nomination provisoire", "Engagement"],
    label_debut: ["Nomination définitive", "Début de carrière"],
    label_avant_entree: ["la nomination provisoire", "l’engagement"],
    label_auto_periode: ["Service provisoire", "Période d’initiation"],
    label_examen: ["Réussite de l’examen de promotion", "Réussite de l’examen de carrière"]
  };
  for (const [id, values] of Object.entries(labels)) $(id).textContent = values[employe ? 1 : 0];
  $("exception_transport").hidden = employe;
  synchroniserGroupes();
}
statut.addEventListener("change", () => { synchroniserStatut(); datesService(); });
groupe.addEventListener("change", synchroniserGroupes);
sous.addEventListener("change", synchroniserExamens);
$("examen_non_reussi").addEventListener("change", synchroniserExamens);
synchroniserStatut();

// Les dates sont contrôlées par le serveur à la soumission, jamais pendant
// la frappe. Ce script ne bloque pas la soumission et ne modifie pas les
// bornes des champs date natifs.
const fmt = s => s ? s.split("-").reverse().join("/") : "—";
const formulaire = $("dossier");

function reductionValide() {
  const champ = $("reduction");
  const valeur = champ.value;
  return !champ.validity.badInput && /^[0-9]{0,3}$/.test(valeur)
    && Number(valeur || "0") <= 12;
}

function afficherReduction() {
  const champ = $("reduction");
  const erreur = $("erreur-reduction");
  const valide = reductionValide();
  erreur.textContent = valide ? "" :
    "La réduction doit être un nombre entier compris entre 0 et 12 mois.";
  erreur.hidden = valide;
  if (valide) champ.removeAttribute("aria-invalid");
  else champ.setAttribute("aria-invalid","true");
}

function datesService() {
  const p = $("nomination_provisoire").value;
  const naissance = $("naissance").value;
  const n = Number($("reduction").value || "0");
  const duree = Number($("duree_service").value);
  let fin = "";
  if (/^\d{4}-\d{2}-01$/.test(p) && (!naissance || p > naissance)
      && reductionValide() && (estEmploye() ? duree === 24 : [24,36].includes(duree))) {
    const [y,m] = p.split("-").map(Number), index = y*12+m-1+duree-n;
    const an = Math.floor(index/12), mois = index%12+1;
    if (an >= 1 && an <= 9999) fin = String(an).padStart(4,"0")+"-"+String(mois).padStart(2,"0")+"-01";
  }
  $("nomination_definitive").textContent = fmt(fin);
  $("auto_debut").textContent = fmt(p);
  $("auto_fin").textContent = fmt(fin);
}
$("reduction").addEventListener("input", () => { afficherReduction(); datesService(); });
$("reduction").addEventListener("change", () => { afficherReduction(); datesService(); });
$("duree_service").addEventListener("change", datesService);
for (const id of ["naissance","nomination_provisoire"]) {
  $(id).addEventListener("change", datesService);
  $(id).addEventListener("blur", datesService);
}
$("ajouter").addEventListener("click", () => {
  $("periodes").append($("periode-template").content.cloneNode(true));
  const local = $("periodes").lastElementChild.querySelector(".employeur-local");
  local.disabled = false;
  local.focus();
});
$("periodes").addEventListener("click", e => {
  if (e.target.matches(".remove")) e.target.closest("tr").remove();
});

// Un champ date facultatif partiellement saisi peut être envoyé comme chaîne
// vide par le navigateur. Transmettre ce cas au serveur, sans annuler le POST.
formulaire.addEventListener("submit", () => {
  formulaire.querySelectorAll('input[name="champ_incomplet"]').forEach(el => el.remove());
  function signaler(champ, cle) {
    if (champ.disabled || !champ.validity.badInput) return;
    const marqueur = document.createElement("input");
    marqueur.type = "hidden";
    marqueur.name = "champ_incomplet";
    marqueur.value = cle;
    formulaire.append(marqueur);
  }
  for (const id of ["naissance","nomination_provisoire","reduction","examen",
                    "examen_2","formation_12","formation_30"]) signaler($(id),id);
  [...$("periodes").querySelectorAll(".periode")].forEach((tr,i) => {
    for (const cle of ["debut","fin"]) signaler(tr.querySelector('input[name="'+cle+'"]'),cle+"_"+(i+1));
  });
});
datesService();
if ($("erreur")) {
  $("erreur").focus({preventScroll:true});
  $("erreur").scrollIntoView({block:"start"});
} else if ($("resultats")) $("resultats").scrollIntoView({block:"start"});

  // Les champs locaux n'ont jamais d'attribut name, même sans ce script.
  // Une simulation et ses corrections restent dans le même document.
  const nomLocal = $("nom-local");
  const lignesLocales = () => [...$("periodes").querySelectorAll(".periode")];
  const saisir = () => ({
    nom: ExportsLocaux.texte(nomLocal.value),
    employeurs: lignesLocales().map(tr => ExportsLocaux.texte(tr.querySelector(".employeur-local").value)),
    dates: lignesLocales().map(tr => [tr.querySelector('[name="debut"]').value,tr.querySelector('[name="fin"]').value])
  });
  nomLocal.disabled = false;
  $("effacer-identifiants").disabled = false;
  lignesLocales().forEach(tr => {tr.querySelector(".employeur-local").disabled = false;});
  let dernierCalcul = null;
  let occupe = false;
  function afficherResultats(ids) {
    if (!$("resultats")) return;
    document.querySelector(".identity-name").textContent=ids.nom || "Simulation sans nom";
    for (const cell of document.querySelectorAll("#table-bonification [data-periode]")) {
      const match = /^Période ([1-9][0-9]*)$/.exec(cell.dataset.periode);
      if (match) cell.textContent=ExportsLocaux.valeur(ids,Number(match[1]));
    }
  }
  if (identifiants) {
    nomLocal.value=identifiants.nom;
    const lignes=lignesLocales();
    // L'ordre de saisie est conservé par le serveur. Refuser toute
    // réattribution si la réponse n'a pas exactement les mêmes dates.
    if (lignes.length===identifiants.dates.length && lignes.every((tr,i)=>
      tr.querySelector('[name="debut"]').value===identifiants.dates[i][0] &&
      tr.querySelector('[name="fin"]').value===identifiants.dates[i][1])) {
      lignes.forEach((tr,i)=>{tr.querySelector(".employeur-local").value=identifiants.employeurs[i];});
    } else {
      identifiants={nom:identifiants.nom,employeurs:lignes.map(()=>""),dates:[]};
    }
    if ($("resultats")) {
      dernierCalcul=identifiants;
      afficherResultats(dernierCalcul);
    }
  } else if ($("resultats")) {
    dernierCalcul=saisir();
    afficherResultats(dernierCalcul);
  }
  function messageLocal(texte, erreur=false) {
    const zone=$("statut-local");
    zone.textContent=texte;
    zone.className=erreur?"error":"privacy-notice";
    zone.hidden=!texte;
    if (erreur) zone.scrollIntoView({block:"start"});
  }
  function verrouiller(v) {
    occupe=v;
    formulaire.inert=v;
    const resultats=$("resultats");
    if (resultats) resultats.inert=v;
    document.querySelector("main").setAttribute("aria-busy",String(v));
  }
  $("effacer-identifiants").addEventListener("click",()=>{
    nomLocal.value="";
    lignesLocales().forEach(tr=>{tr.querySelector(".employeur-local").value="";});
    if (dernierCalcul) {
      dernierCalcul={nom:"",employeurs:dernierCalcul.employeurs.map(()=>""),dates:dernierCalcul.dates};
      afficherResultats(dernierCalcul);
    }
    messageLocal("Les identifiants locaux ont été effacés de cette page. Les fichiers déjà téléchargés ne sont pas modifiés.");
  });

  // Autoriser uniquement les paramètres de calcul connus. Pas de champ
  // libre d'identité, même si un ancien contrôle réapparaît.
  const autorises=new Set(["statut","naissance","nomination_provisoire","groupe",
    "sous_groupe_id","duree_service","reduction","examen","examen_non_reussi",
    "formation_12","formation_30","examen_2","debut","fin","champ_incomplet"]);
  function corps(form) {
    const p=new URLSearchParams();
    for (const [k,v] of new FormData(form)) if (autorises.has(k)) p.append(k,v);
    return p;
  }
  function post(route,body) {
    return fetch(route,{method:"POST",body,credentials:"same-origin",redirect:"error",
      cache:"no-store",headers:{"Accept":"text/html, application/pdf, application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}});
  }
  function erreurHTTP(r) {
    const retry=r.headers.get("Retry-After");
    return "Demande non traitée (HTTP "+r.status+"). "+(retry?"Réessayez après "+retry+" seconde(s).":"Vérifiez votre saisie ou réessayez.");
  }

  formulaire.addEventListener("submit",async e=>{
    e.preventDefault();
    if (occupe) return;
    const ids=saisir(), body=corps(formulaire);
    verrouiller(true);
    messageLocal("Calcul en cours…");
    try {
      const r=await post("/calculer",body);
      if (![200,422].includes(r.status)) throw new Error(erreurHTTP(r));
      if (!(r.headers.get("Content-Type")||"").startsWith("text/html")) throw new Error("Réponse de calcul inattendue.");
      const reponse=new DOMParser().parseFromString(await r.text(),"text/html");
      const main=reponse.querySelector("main");
      if (!main || !main.querySelector("#dossier")) throw new Error("Formulaire non traité. Vérifiez votre saisie.");
      document.querySelector("main").replaceWith(document.importNode(main,true));
      initialiserFormulaire(ids);
    } catch (err) {
      verrouiller(false);
      messageLocal(err.message || "Calcul impossible. Votre saisie est toujours présente.",true);
    }
  });

  const exportForm=$("export-fiche");
  if (exportForm) exportForm.addEventListener("submit",async e=>{
    e.preventDefault();
    if (occupe || !dernierCalcul) return;
    const route=e.submitter && e.submitter.id==="imprimer"?"/imprimer":"/exporter";
    const pdf=route==="/imprimer";
    const body=corps(exportForm);
    const ids=dernierCalcul;
    const nomFichier=(exportForm.querySelector('[name="statut"]').value==="EMPLOYE"?"Fiche_indemnite":"Fiche_de_traitement")+(pdf?".pdf":".xlsx");
    const mime=pdf?"application/pdf":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
    verrouiller(true);
    messageLocal("Préparation du document…");
    try {
      const r=await post(route,body);
      if (!r.ok) throw new Error(erreurHTTP(r));
      if (!(r.headers.get("Content-Type")||"").startsWith(mime)) throw new Error("Document inattendu.");
      const bytes=new Uint8Array(await r.arrayBuffer());
      // Aucun identifiant local : conserver exactement le document serveur.
      const personnaliser=ids.nom || ids.employeurs.some(Boolean);
      let resultat=bytes;
      if (personnaliser) {
        try {
          resultat=pdf?await ExportsLocaux.pdf(bytes,ids):ExportsLocaux.xlsx(bytes,ids);
        } catch (_) {
          // Pas d'export incomplet silencieux, ni journalisation des erreurs
          // des bibliothèques (elles peuvent contenir un nom).
          throw new Error(pdf?
            "Personnalisation PDF impossible. Abrégez les libellés ou effacez les identifiants locaux et complétez les champs PDF après téléchargement.":
            "Personnalisation Excel impossible. Réessayez ou effacez les identifiants locaux pour exporter une fiche sans nom.");
        }
      }
      const url=URL.createObjectURL(new Blob([resultat],{type:mime}));
      const lien=document.createElement("a");
      lien.href=url; lien.download=nomFichier;
      document.body.append(lien); lien.click(); lien.remove();
      setTimeout(()=>URL.revokeObjectURL(url),1000);
      messageLocal("Document préparé sur votre appareil.");
    } catch (err) {
      messageLocal(err.message || "Export impossible.",true);
    } finally {verrouiller(false);}
  });
}
initialiserFormulaire();
