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
  const premier = !["A1", "A2", ""].includes(groupe.value);
  const second = !estEmploye() && sous.value === "C2bis_TRANSPORT";
  const formation12 = !estEmploye() || groupe.value === "B1";
  $("champ_formation_12").hidden = !formation12;
  $("champ_formation_12").querySelector("input").disabled = !formation12;
  $("premier_examen").hidden = !premier;
  $("examen_non_reussi").disabled = !premier;
  $("examen").disabled = !premier || $("examen_non_reussi").checked;
  $("deuxieme_examen").hidden = !second;
  $("examen_2").disabled = !second;
  $("label_formation_12").textContent = groupe.value === "A1" && !estEmploye() ?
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

const fmt = s => s ? s.split("-").reverse().join("/") : "—";
// Comparer les jours civils originaux, sans report au mois suivant.
function jourAdjacent(s, delta) {
  if (!s || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return "";
  const d = new Date(s + "T00:00:00Z");
  if (Number.isNaN(d.getTime())) return "";
  d.setUTCDate(d.getUTCDate() + delta);
  const an = d.getUTCFullYear();
  return an >= 1 && an <= 9999 ? d.toISOString().slice(0,10) : "";
}
function borne(el, attribut, valeur) {
  if (valeur) el.setAttribute(attribut, valeur);
  else el.removeAttribute(attribut);
}
function validerDates(fin, p) {
  const naissance = $("naissance").value;
  const entree = estEmploye() ? "l’engagement" : "la nomination provisoire";
  const debutCarriere = estEmploye() ? "au début de carrière" : "à la nomination définitive";
  for (const tr of $("periodes").querySelectorAll(".periode")) {
    const debut = tr.querySelector('input[name="debut"]'), terme = tr.querySelector('input[name="fin"]');
    borne(debut,"min",jourAdjacent(naissance,1));
    borne(debut,"max",jourAdjacent(p,-1));
    borne(terme,"min",debut.value);
    borne(terme,"max",jourAdjacent(p,-1));
    debut.setCustomValidity(debut.value && naissance && debut.value <= naissance ?
      "Le début doit être strictement postérieur à la date de naissance." :
      debut.value && p && debut.value >= p ?
      "Le début doit être strictement antérieur à " + entree + "." : "");
    terme.setCustomValidity(terme.value && p && terme.value >= p ?
      "La fin doit être strictement antérieure à " + entree + "." :
      terme.value && debut.value && terme.value < debut.value ?
      "La fin ne peut pas précéder le début." : "");
  }
  for (const [id, precedent] of [
    ["examen",null],["formation_12",null],["formation_30","formation_12"],["examen_2","examen"]
  ]) {
    const el = $(id);
    const avant = precedent && !$(precedent).disabled ? $(precedent).value : "";
    const limite = avant && avant > fin ? avant : fin;
    borne(el,"min",el.disabled ? "" : jourAdjacent(limite,1));
    el.setCustomValidity(el.disabled || !el.value ? "" :
      fin && el.value <= fin ?
        "La date doit être strictement postérieure " + debutCarriere + "." :
      avant && el.value <= avant ?
        (id === "examen_2" ? "La date doit être strictement postérieure au premier examen de promotion." :
          "La date doit être strictement postérieure à l’accomplissement des 12 jours de formation ou du cycle de management public.") : "");
  }
}
function erreurChamp(input, id, message) {
  input.setCustomValidity(message);
  if (message) input.setAttribute("aria-invalid","true");
  else input.removeAttribute("aria-invalid");
  const erreur = $(id);
  erreur.textContent = message;
  erreur.hidden = !message;
}
function datesService() {
  const input = $("nomination_provisoire"), p = input.value;
  const red = $("reduction"), n = red.value === "" ? 0 : Number(red.value);
  const duree = Number($("duree_service").value);
  const first = /^\d{4}-\d{2}-01$/.test(p);
  const naissance = $("naissance").value;
  const entree = estEmploye() ? "L’engagement" : "La nomination provisoire";
  borne(input,"min",jourAdjacent(naissance,1));
  const erreurEntree = p && naissance && p <= naissance ?
    entree + " doit être strictement postérieur" + (estEmploye() ? "" : "e") + " à la date de naissance." :
    p && !first ? entree + " doit être le premier du mois." : "";
  erreurChamp(input,"erreur_entree",erreurEntree);
  const erreurReduction = red.validity.badInput || !Number.isInteger(n) || n < 0 || n > 12 ?
    "La réduction doit être un nombre entier compris entre 0 et 12 mois." : "";
  erreurChamp(red,"erreur_reduction",erreurReduction);
  const ok = first && !erreurEntree && !erreurReduction && (estEmploye() ? duree === 24 : [24,36].includes(duree));
  let fin = "";
  if (ok) {
    const [y,m] = p.split("-").map(Number), index = y*12+m-1+duree-n;
    const an = Math.floor(index/12), mois = index%12+1;
    if (an <= 9999) fin = String(an).padStart(4,"0")+"-"+String(mois).padStart(2,"0")+"-01";
  }
  $("nomination_definitive").textContent = fmt(fin);
  $("auto_debut").textContent = fmt(p);
  $("auto_fin").textContent = fmt(fin);
  validerDates(fin, p);
}
// Les champs date natifs émettent input/change pendant la saisie des
// segments jour, mois et année. Ne pas valider une année encore incomplète.
const formulaire = $("dossier");
const estDate = el => el instanceof HTMLInputElement && el.type === "date";
formulaire.addEventListener("focusin", e => {
  if (!estDate(e.target)) return;
  const champ = e.target;
  // Les bornes dynamiques peuvent gêner la saisie segmentée selon le navigateur.
  champ.removeAttribute("min");
  champ.removeAttribute("max");
  if (champ.id === "nomination_provisoire") erreurChamp(champ,"erreur_entree","");
  else champ.setCustomValidity("");
});
formulaire.addEventListener("focusout", e => {
  if (estDate(e.target) && e.relatedTarget !== e.target) datesService();
});
function actualiserSaisie(e) {
  if (estDate(e.target)) return;
  datesService();
}
formulaire.addEventListener("input", actualiserSaisie);
formulaire.addEventListener("change", actualiserSaisie);
// Notamment en cas de validation au clavier sans quitter le champ date.
formulaire.addEventListener("submit", e => {
  datesService();
  if (!formulaire.reportValidity()) e.preventDefault();
});
$("ajouter").addEventListener("click", () => {
  $("periodes").append($("periode-template").content.cloneNode(true));
  datesService();
  $("periodes").lastElementChild.querySelector("input").focus();
});
$("periodes").addEventListener("click", e => {
  if (e.target.matches(".remove")) e.target.closest("tr").remove();
});
datesService();
if ($("resultats")) $("resultats").scrollIntoView({block:"start"});
if ($("erreur")) $("erreur").scrollIntoView({block:"center"});
