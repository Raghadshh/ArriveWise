const el = id => document.getElementById(id);
const names = {AA:"American", UA:"United", F9:"Frontier", MQ:"Envoy", OO:"SkyWest"};
const examples = [
  {carrier:"AA", dep:"08:00", arr:"09:15", price:219},
  {carrier:"UA", dep:"12:00", arr:"13:15", price:179},
  {carrier:"F9", dep:"13:30", arr:"14:45", price:119}
];
let flights = examples.slice(), editing;
const percent = p => (p * 100).toFixed(1) + "%";
const money = value => "$" + value.toLocaleString("en-US", {maximumFractionDigits:2});
const clock = t => (+t.slice(0,2) % 12 || 12) + t.slice(2) + (+t.slice(0,2)<12?" am":" pm");

function render() {
  el("percent").value = el("chance").value + "%";
  el("list").replaceChildren();
  if (!el("prefs").checkValidity()) {
    el("notice").textContent = "Complete the travel preferences to compare flights.";
    return;
  }
  const prefs = {day:el("day").value, by:el("by").value, early:el("early").value,
    budget:+el("budget").value, minimum:+el("chance").value/100};
  const rows = rank(flights, prefs);
  const best = rows.find(r => !r.status);
  el("notice").textContent = best ? "Lowest qualifying fare · " + names[best.carrier] +
    " at " + money(best.price) : "No match. Adjust your preferences or add another flight.";
  for (const r of rows) {
    const card = document.createElement("article");
    if (r === best) card.className = "best";
    const drivers = r.effects.sort((a,b) => Math.abs(b[1])-Math.abs(a[1])).slice(0,3)
      .map(([k,v]) => k.replaceAll("_"," ") + " " + (v>0?"+":"") + v.toFixed(2)).join(", ");
    card.innerHTML = `
      <div><strong>${names[r.carrier]}</strong><span>${r === best?"✓ Best match":r.status || "Qualifies"}</span></div>
      <div><strong>${clock(r.dep)} → ${clock(r.arr)}</strong>
      <span>${Math.abs(r.buffer)} min ${r.buffer<0?"after":"before"} deadline</span></div>
      <div><strong>${percent(r.p)}</strong><span>By deadline</span><meter aria-label="Deadline probability" value="${r.p}"></meter></div>
      <strong>${money(r.price)}</strong>
      <div><button>Edit</button> <button>Remove</button></div>
      <details><summary>Why this estimate?</summary>
      <p>The model estimates a ${percent(r.p30)} chance of reaching the gate by 30 minutes after scheduled arrival.
      ${r.buffer===30?"This matches your deadline.":"The deadline adjustment uses "+r.n+" historical flights "+(r.pooled?"across all departure times.":"in this departure window.")}</p>
      Largest model contributions in log odds: ${drivers}. Positive values raise the model score. These are associations.</details>`;
    const [edit, remove] = card.querySelectorAll("button");
    edit.onclick = () => openEditor(r.index);
    remove.onclick = () => { flights.splice(r.index, 1); render(); };
    el("list").append(card);
  }
}

for (const c of DATA.carriers) el("carrier").add(new Option(names[c]+" ("+c+")", c));
function openEditor(index) {
  editing = index;
  const f = flights[index] || {carrier:"AA", dep:"", arr:"", price:""};
  el("title").textContent = flights[index] ? "Edit flight" : "Add flight";
  for (const key of ["carrier","dep","arr"]) el(key).value = f[key];
  el("fare").value = f.price;
  el("arr").setCustomValidity("");
  el("editor").showModal();
}
el("flight").oninput = () => el("arr").setCustomValidity("");
el("flight").onsubmit = event => {
  event.preventDefault();
  const dep = el("dep").value, arr = el("arr").value;
  if (minutes(arr) + 60 <= minutes(dep)) {
    el("arr").setCustomValidity("Check the same-day arrival time in Denver.");
    el("arr").reportValidity();
    return;
  }
  flights[editing] = {carrier:el("carrier").value, dep, arr, price:+el("fare").value};
  el("editor").close();
  render();
};
el("prefs").oninput = render;
el("prefs").onsubmit = e => e.preventDefault();
el("add").onclick = () => openEditor(flights.length);
el("cancel").onclick = () => el("editor").close();
el("method").onclick = () => el("about").showModal();
el("close").onclick = () => el("about").close();
el("reset").onclick = () => { flights = examples.slice(); el("prefs").reset(); render(); };
render();
