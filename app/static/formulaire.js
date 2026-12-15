"use strict";
const $ = id => document.getElementById(id);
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
  $("periodes").lastElementChild.querySelector("input").focus();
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
