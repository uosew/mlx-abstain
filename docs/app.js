"use strict";
const $ = id => document.getElementById(id);
const buttons = [...document.querySelectorAll("[data-key]")];
const methods = {
  "mlx-abstain": "mlx-abstain scales each horizon’s band using recent one-step errors. Compare the same window with One-step IID to see why uncertainty changes with lead time.",
  Split: "Split conformal uses a fixed error quantile for each horizon. The band changes with lead time but stays the same width across windows.",
  IID: "One-step IID reuses a single estimate of recent noise for every horizon. Its narrow band often misses the measured temperature further ahead."
};
const reasons = {
  impulsive_outliers: "A spike in recent errors triggered the gate.",
  regime_shift: "The pattern of recent errors changed abruptly."
};
const sum = values => values.reduce((a,b) => a+b, 0);
const indices = replay.reason.map((_,i) => i);
const stops = indices.filter(i => replay.reason[i]);
const n = indices.length;
let index = 141;
let method = "mlx-abstain";

function widths(key, i) {
  const values = replay.width[key];
  if (key === "Split") return values;
  if (key === "IID") return Array(16).fill(values[i][0]);
  return values[i];
}
const fullWidth = (key,i) => 2 * sum(widths(key,i)) / 16;
const fmtWidth = value => value.toFixed(2) + " °C";
for (const button of buttons) {
  const key = button.dataset.key;
  const row = $("summary").insertRow();
  const coverage = 100 * sum(replay.hits[key].map(sum)) / (16*n);
  row.insertCell().textContent = button.textContent;
  row.insertCell().textContent = coverage.toFixed(2) + "%";
  row.insertCell().textContent = fmtWidth(sum(indices.map(i => fullWidth(key,i))) / n);
  button.onclick = () => { method = key; render(); };
}

function draw() {
  const chart = $("chart");
  const w = chart.clientWidth, h = chart.clientHeight;
  const origin = 64 + index * 4;
  const actual = replay.actual.slice(origin-12, origin+17);
  const pred = replay.forecast[index];
  const half = widths(method,index);
  const upper = pred.map((v,i) => v+half[i]);
  const lower = pred.map((v,i) => v-half[i]);
  // Use one vertical scale for all three choices within a window.
  const extent = pred.map((_,i) => Math.max(...buttons.map(b => widths(b.dataset.key,index)[i])));
  const low = Math.floor(Math.min(...actual,...pred.map((p,i) => p-extent[i]))-0.5);
  const high = Math.ceil(Math.max(...actual,...pred.map((p,i) => p+extent[i]))+0.5);
  const x = t => 33 + (w-54)*(t+12)/28;
  const y = v => 27 + (h-60)*(high-v)/(high-low);
  const point = (t,v) => x(t)+","+y(v);
  const label = (a,b,value,anchor="middle") =>
    '<text x="'+a+'" y="'+b+'" text-anchor="'+anchor+'" fill="#506178" font-size="12">'+value+'</text>';
  const line = (values,start) => values.map((v,i) => point(i+start,v)).join(" ");
  let svg = "";
  const tick = high-low > 20 ? 5 : high-low > 12 ? 4 : 2;
  for (let t = Math.ceil(low/tick)*tick; t <= high; t+=tick) {
    svg += '<path d="M33 '+y(t)+'H'+(w-21)+'" stroke="#e1e7f1"/>' + label(25,y(t)+4,t+"°","end");
  }
  for (const t of [-12,-6,0,4,8,12,16]) {
    if (w < 430 && [-6,4,12].includes(t)) continue;
    svg += label(x(t),h-7,t===0 ? "Now" : (t>0 ? "+" : "")+t+"s");
  }
  svg += label(x(-6),16,"History")+label(x(8),16,"Forecast");
  svg += '<path d="M'+x(0)+' 24V'+(h-28)+'" stroke="#7889a1" stroke-dasharray="4 4"/>';
  svg += '<polygon points="'+line(upper,1)+' '+lower.map((v,i)=>point(i+1,v)).reverse().join(" ")+'" fill="#d9e7ff" stroke="#83aaff"/>';
  svg += '<polyline points="'+line(pred,1)+'" stroke="#234fd9" stroke-dasharray="6 4" stroke-width="2.5" fill="none"/>';
  svg += '<polyline points="'+line(actual,-12)+'" stroke="#142339" stroke-width="2.5" stroke-linejoin="round" fill="none"/>';
  pred.forEach((v,i) => {
    const obs = actual[i+13];
    const hit = replay.hits[method][index][i];
    svg += '<circle cx="'+x(i+1)+'" cy="'+y(obs)+'" r="'+(hit?2.6:4)+'" fill="'+(hit?"#142339":"#c84113")+'"><title>+'+(i+1)+'s · Measured '+obs.toFixed(2)+' °C · Forecast '+v.toFixed(2)+' ± '+half[i].toFixed(2)+' °C · '+(hit?"inside":"outside")+'</title></circle>';
  });
  chart.innerHTML = svg;
  chart.setAttribute("aria-label","Window "+(index+1)+". Measured temperature at +16 seconds "+actual[28].toFixed(2)+" °C. Forecast "+pred[15].toFixed(2)+" ± "+half[15].toFixed(2)+" °C.");
}
function render() {
  const reason = replay.reason[index];
  $("num").textContent = index+1;
  $("window").value = index+1;
  $("prev").disabled = index===0;
  $("next").disabled = index===n-1;
  $("decision").textContent = reason ? "ABSTAIN" : "ACCEPT";
  $("decision").classList.toggle("stop",!!reason);
  $("why").textContent = reason ? reasons[reason]+" The chart shows the withheld forecast for inspection." : "The gate released this forecast. Orange dots mark any temperatures outside the selected band.";
  $("hits").textContent = sum(replay.hits[method][index])+" / 16";
  $("width").textContent = fmtWidth(fullWidth(method,index));
  $("method").textContent = methods[method];
  buttons.forEach((b,i) => {
    const active = b.dataset.key === method;
    b.setAttribute("aria-pressed",active);
    $("summary").rows[i].classList.toggle("active",active);
  });
  const fragment = "#window="+(index+1)+"&method="+method;
  $("link").href = fragment;
  if (location.hash && location.hash !== fragment) history.replaceState(null, "", fragment);
  draw();
}
function loadWindow() {
  const params = new URLSearchParams(location.hash.slice(1));
  const number = Number(params.get("window"));
  index = Number.isInteger(number) && number>=1 && number<=n ? number-1 : 141;
  const key = params.get("method");
  method = buttons.some(b => b.dataset.key===key) ? key : "mlx-abstain";
  render();
}
$("prev").onclick = () => { index = Math.max(0,index-1); render(); };
$("next").onclick = () => { index = Math.min(n-1,index+1); render(); };
$("window").oninput = event => { index = Number(event.target.value)-1; render(); };
$("jump").onclick = () => { index = stops.find(i => i>index) ?? stops[0]; render(); };
window.addEventListener("hashchange",loadWindow);
new ResizeObserver(draw).observe($("chart"));
loadWindow();
