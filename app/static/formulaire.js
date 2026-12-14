"use strict";
const $ = id => document.getElementById(id);
const groupe = $("groupe"), sous = $("sous_groupe_id");
const allOptions = [...sous.querySelectorAll("optgroup")].map(node => node.cloneNode(true));

function synchroniserGroupes() {
  const ancienne = sous.value;
  sous.replaceChildren(new Option("Sélectionner", ""));
  for (const opt of allOptions) {
    if (opt.dataset.groupe === groupe.value) sous.append(opt.cloneNode(true));
  }
  if ([...sous.options].some(o => o.value === ancienne)) sous.value = ancienne;
  else sous.value = "";
  sous.disabled = !groupe.value;
  synchroniserExamens();
}
function synchroniserExamens() {
  const premier = !["A1", "A2", ""].includes(groupe.value);
  const second = sous.value === "C2bis_TRANSPORT";
  $("premier_examen").hidden = !premier;
  $("examen_non_reussi").disabled = !premier;
  $("examen").disabled = !premier || $("examen_non_reussi").checked;
  $("deuxieme_examen").hidden = !second;
  $("examen_2").disabled = !second;
  $("label_formation_12").textContent = groupe.value === "A1" ?
    "Accomplissement du cycle de management public" : "Accomplissement des 12 jours de formation continue";
}
groupe.addEventListener("change", synchroniserGroupes);
sous.addEventListener("change", synchroniserExamens);
$("examen_non_reussi").addEventListener("change", synchroniserExamens);
synchroniserGroupes();

const fmt = s => s ? s.split("-").reverse().join("/") : "—";
function datesService() {
  const input = $("nomination_provisoire"), p = input.value;
  const red = $("reduction"), n = red.value === "" ? 0 : Number(red.value);
  const duree = Number($("duree_service").value);
  const first = /^\d{4}-\d{2}-01$/.test(p);
  input.setCustomValidity(p && !first ? "La nomination provisoire doit être le premier du mois." : "");
  const ok = first && Number.isInteger(n) && n >= 0 && n <= 12 && [24,36].includes(duree);
  let fin = "";
  if (ok) {
    const [y,m] = p.split("-").map(Number), index = y*12+m-1+duree-n;
    const an = Math.floor(index/12), mois = index%12+1;
    if (an <= 9999) fin = String(an).padStart(4,"0")+"-"+String(mois).padStart(2,"0")+"-01";
  }
  $("nomination_definitive").textContent = fmt(fin);
  $("auto_debut").textContent = fmt(p);
  $("auto_fin").textContent = fmt(fin);
  for (const el of $("periodes").querySelectorAll('input[type="date"]')) {
    if (p) el.max = p; else el.removeAttribute("max");
  }
}
for (const id of ["nomination_provisoire","reduction","duree_service"]) {
  $(id).addEventListener("input", datesService);
  $(id).addEventListener("change", datesService);
}
$("ajouter").addEventListener("click", () => {
  $("periodes").append($("periode-template").content.cloneNode(true));
  datesService();
  $("periodes").lastElementChild.querySelector("input").focus();
});
$("periodes").addEventListener("click", e => {
  if (e.target.matches(".remove")) e.target.closest("tr").remove();
});
datesService();
if ($("imprimer")) $("imprimer").addEventListener("click", () => window.print());
if ($("resultats")) $("resultats").scrollIntoView({block:"start"});
if ($("erreur")) $("erreur").scrollIntoView({block:"center"});
