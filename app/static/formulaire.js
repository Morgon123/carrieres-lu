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
    erreurChamp(debut,null,debut.value && naissance && debut.value <= naissance ?
      "Le début doit être strictement postérieur à la date de naissance." :
      debut.value && p && debut.value >= p ?
      "Le début doit être strictement antérieur à " + entree + "." : "");
    erreurChamp(terme,null,terme.value && p && terme.value >= p ?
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
    erreurChamp(el,null,el.disabled || !el.value ? "" :
      fin && el.value <= fin ?
        "La date doit être strictement postérieure " + debutCarriere + "." :
      avant && el.value <= avant ?
        (id === "examen_2" ? "La date doit être strictement postérieure au premier examen de promotion." :
          "La date doit être strictement postérieure à l’accomplissement des 12 jours de formation ou du cycle de management public.") : "");
  }
}
let compteurErreurs = 0;
function afficherErreur(input, id, message) {
  let erreur = id ? $(id) : input.parentElement.querySelector('[data-erreur-champ]');
  if (!erreur && !message) return;
  if (!erreur) {
    erreur = document.createElement("small");
    erreur.className = "field-error";
    erreur.dataset.erreurChamp = "";
    erreur.id = "erreur-champ-" + (++compteurErreurs);
    erreur.setAttribute("aria-live","polite");
    input.insertAdjacentElement("afterend",erreur);
    const description = input.getAttribute("aria-describedby");
    input.setAttribute("aria-describedby",[description,erreur.id].filter(Boolean).join(" "));
  }
  if (message) input.setAttribute("aria-invalid","true");
  else input.removeAttribute("aria-invalid");
  erreur.textContent = message;
  erreur.hidden = !message;
}
function idErreur(input) {
  return input.id === "nomination_provisoire" ? "erreur_entree" :
    input.id === "reduction" ? "erreur_reduction" : null;
}
function erreurChamp(input, id, message) {
  input.setCustomValidity(message);
  afficherErreur(input,id,message);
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
  // Conserver le message après une tentative de validation, même si le champ reçoit le focus.
});
formulaire.addEventListener("focusout", e => {
  if (estDate(e.target) && e.relatedTarget !== e.target) datesService();
});
function actualiserSaisie(e) {
  if (e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement) {
    erreurChamp(e.target,idErreur(e.target),"");
  }
  $("erreurs_formulaire").hidden = true;
  if (estDate(e.target)) return;
  datesService();
}
formulaire.addEventListener("input", actualiserSaisie);
formulaire.addEventListener("change", e => {
  // Certains navigateurs émettent change après focusout : ne pas effacer l’erreur.
  if (!estDate(e.target)) actualiserSaisie(e);
});
// La validation native peut bloquer submit avant que nos messages soient affichés.
// Avec JS, contrôler explicitement toutes les contraintes au moment de submit.
// Sans JS, les contraintes HTML et la validation serveur restent actives.
formulaire.noValidate = true;
// Ne pas déplacer le bouton sous le pointeur en affichant une erreur lors
// du blur provoqué par mousedown. Le clic déclenche ensuite la validation.
formulaire.addEventListener("mousedown", e => {
  if (e.target.closest('button[type="submit"]')) e.preventDefault();
});
formulaire.addEventListener("submit", e => {
  datesService();
  const invalides = [];
  for (const champ of formulaire.elements) {
    if (!champ.willValidate) continue;
    if (champ.validity.valid) {
      afficherErreur(champ,idErreur(champ),"");
      continue;
    }
    const message = champ.validity.customError ? champ.validationMessage :
      champ.validity.badInput ? "Saisissez une valeur complète et valide." :
      champ.validity.valueMissing ? "Ce champ est obligatoire." :
      "Saisissez une valeur valide.";
    afficherErreur(champ,idErreur(champ),message);
    invalides.push(champ);
  }
  const resume = $("erreurs_formulaire");
  resume.hidden = !invalides.length;
  if (invalides.length) {
    e.preventDefault();
    invalides[0].focus();
  }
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
