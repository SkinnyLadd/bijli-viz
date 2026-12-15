import {hour, svg, axis, line, path, responsive, powerAxes, blue, orange, failure} from "./charts.js";

const $ = selector => document.querySelector(selector);
const home = $("#home"), month = $("#month"), time = $("#hour"), plots = $("#plots");
const months = "January February March April May June July August September October November December".split(" ");
const query = new URLSearchParams(location.search);
let data, days, request = 0;
const kind = () => $("input[name=day]:checked").value;
const selectedHome = () => data.households.find(h => h.id === home.value);
const kw = value => value.toFixed(value > 0 && value < .01 ? 3 : 2);
const maximum = values => Math.max(...values.filter(Number.isFinite));

function dayAxes(chart, values, right, top) {
  const axes = powerAxes(chart, 24, values, right, top);
  const {x, bottom, end} = axes;
  const step = end < 520 ? 6 : 3;
  for (let h = 0; h < 24; h += step)
    axis(chart, x(h+.5), bottom+23, hour(h));
  const h = Number(time.value);
  axes.selection = svg(chart, "rect", {x:x(h), y:axes.top, width:x(1)-x(0), height:bottom-axes.top,
    fill:blue, "fill-opacity":.08, stroke:blue});
  chart.onclick = event => {
    const px = event.clientX - chart.getBoundingClientRect().left;
    if (px < x(0) || px > end) return;
    time.value = Math.min(23, Math.floor((px-x(0))*24/(end-x(0))));
    draw();
    save();
  };
  return axes;
}

function profile(h) {
  const chart = $("#profile"), direct = innerWidth > 700;
  const p = data.profiles[h.id][month.value], city = data.cities[h.city][month.value];
  const series = [
    [p.mean, "Hourly mean", blue, 3, "none"],
    [p.peak, "Highest minute", orange, 3, "8 5"],
    [city.mean, h.city, "#667389", 2, "2 5"]
  ];
  const {x,y,end,bottom,selection} = dayAxes(chart, [...p.peak,...city.mean], direct ? 155 : 6);
  const points = values => values.map((v,i) => v === null ? null : [x(i+.5),y(v)]);
  const upper = points(p.peak), lower = points(p.mean);
  // Close each continuous band separately so missing hours stay empty.
  let start = 0;
  for (let i = 0; i <= 24; i++) {
    if (upper[i] && lower[i]) continue;
    if (i > start) path(chart, [...upper.slice(start,i), ...lower.slice(start,i).reverse()],
      "none", 0, {fill:"#fce7da"});
    start = i+1;
  }
  chart.append(selection);
  const labels = [];
  for (const [values,name,color,width,dash] of series) {
    const pts = points(values);
    path(chart, pts, color, width, {"stroke-dasharray":dash});
    pts.forEach((pt,i) => {
      if (pt && !pts[i-1] && !pts[i+1]) svg(chart,"circle",{cx:pt[0],cy:pt[1],r:3,fill:color});
    });
    if (direct) labels.push({point:pts.findLast(Boolean),name,color});
  }
  // Leave room between labels even when the three lines converge.
  labels.sort((a,b) => a.point[1]-b.point[1]);
  let last = -10;
  labels.forEach(({point,name,color},i) => {
    last = Math.min(bottom-(2-i)*23, Math.max(last+23,point[1]));
    line(chart,...point,end+9,last,color);
    axis(chart,end+14,last+5,name,"start");
  });
  if (direct) {
    const text = axis(chart,0,0,"hidden by the hourly average");
    const radius = Math.ceil((text.getComputedTextLength()+14)/(x(1)-x(0))/2);
    let room = 26;
    for (let i = radius; i < 24-radius; i++) {
      const slice = pts => pts.slice(i-radius,i+radius+1);
      const a = slice(upper), b = slice(lower);
      if (a.includes(null) || b.includes(null)) continue;
      const top = Math.max(...a.map(pt => pt[1])), base = Math.min(...b.map(pt => pt[1]));
      const mid = (top+base)/2;
      const cityY = slice(points(city.mean)).filter(Boolean).map(pt => pt[1]);
      if (base-top <= room || (Math.min(...cityY)<mid+13 && Math.max(...cityY)>mid-13)) continue;
      room = base-top;
      text.setAttribute("x",x(i+.5));
      text.setAttribute("y",mid+5);
    }
    if (room === 26) text.remove();
  }
  const n = Math.max(...p.days);
  $("#profile-title").textContent = `A typical ${months[month.value-1]} day`;
  $("#support").textContent = `Mean of ${n} usable day${n===1?"":"s"}. ${h.city}: mean of ${city.households} homes.`;
  chart.setAttribute("aria-label",`${h.id}: highest hourly mean ${kw(maximum(p.mean))} kW, highest mean minute peak ${kw(maximum(p.peak))} kW. Selected ${hour(+time.value)}.`);
}

function minutes(chart, values, x, y, width) {
  path(chart,values.map((v,i) => v === null ? null : [x(i+.5),y(v)]),orange,width);
  values.forEach((v,i) => {
    if (v !== null && values[i-1] == null && values[i+1] == null)
      svg(chart,"circle",{cx:x(i+.5),cy:y(v),r:width,fill:orange});
  });
}

function trace(day) {
  const chart = $("#trace");
  const {x,y,bottom,top,end,selection} = dayAxes(chart, day.minutes, 6, day.cuts.length ? 36 : 28);
  day.hour_mean.forEach((mean,h) => {
    if (mean === null) return;
    svg(chart,"rect",{x:x(h),y:y(mean),width:x(h+1)-x(h),height:bottom-y(mean),fill:"#cfe1fa"});
    line(chart,x(h),y(mean),x(h+1),y(mean),blue,2);
  });
  for (const [start,stop] of day.cuts) {
    svg(chart,"rect",{x:x(start/60),y:top,width:x((stop+1)/60)-x(start/60),
      height:bottom-top,fill:"#667389",opacity:.35});
  }
  if (day.cuts.length) {
    const [start,stop] = day.cuts[0], center = x((start+stop+1)/120);
    const at = Math.max(102,Math.min(end-54,center));
    axis(chart,at,19,"likely supply cut");
    line(chart,at,23,center,top,"#667389");
  }
  chart.append(selection);
  minutes(chart,day.minutes,i => x(i/60),y,1.6);
  const date = new Date(day.date+"T00:00:00").toLocaleDateString("en-GB",
    {weekday:"long",day:"numeric",month:"long",year:"numeric"});
  $("#date").textContent = date;
  $("#reason").textContent = kind() === "peak" ? "The day with this home's highest minute of the month."
    : "The day closest to this home's median for the month.";
  chart.setAttribute("aria-label",`${date}: highest minute ${kw(maximum(day.minutes))} kW. Selected ${hour(+time.value)}. ${day.cuts.length} likely supply cuts.`);
}

function zoom(day) {
  const chart = $("#zoom"), h = +time.value;
  const values = day.minutes.slice(h*60,h*60+60), mean = day.hour_mean[h];
  const count = values.filter(Number.isFinite).length, peak = maximum(values);
  const {x,y,bottom,end} = powerAxes(chart,60,values);
  for (const i of [0,15,30,45]) axis(chart,x(i),bottom+23,i ? i : "0 min",i ? "middle" : "start");
  axis(chart,end,bottom+23,"60","end");
  minutes(chart,values,x,y,2.5);
  if (mean !== null) line(chart,x(0),y(mean),end,y(mean),blue,2,"7 4");
  let sentence;
  if (count === 0) sentence = "This hour has no valid minutes, so it has no average.";
  else if (count === 1) sentence = "This hour has only 1 valid minute, so it has no average.";
  else if (mean === null) sentence = count === 60
    ? "This hour falls in a near-zero stretch of a day or longer, so it has no average."
    : `This hour has only ${count} valid minutes, so it has no average.`;
  else if (!peak) sentence = "Every minute in this hour reads zero.";
  else sentence = `The highest minute is ${kw(peak)} kW and the hourly average ${kw(mean)} kW, so the average hides ${Math.round(100*(1-mean/peak))}% of the peak.`;
  $("#interval").textContent = `${hour(h)} to ${hour(h+1)}`;
  $("#summary").textContent = sentence;
  chart.setAttribute("aria-label",`${hour(h)}, ${count} valid minute${count===1?"":"s"}. ${sentence}`);
}

function draw() {
  if (!days || !plots.clientWidth) return;
  const day = days[month.value][kind()];
  profile(selectedHome());
  trace(day);
  zoom(day);
}

function update(initialHour) {
  if (!days) return;
  const values = days[month.value][kind()].minutes;
  time.value = /^(?:[0-9]|1[0-9]|2[0-3])$/.test(initialHour)
    ? initialHour : Math.floor(values.indexOf(maximum(values))/60);
  draw();
}

function save() {
  const state = new URLSearchParams({home:home.value,month:month.value,day:kind(),hour:time.value});
  history.replaceState(null,"","?"+state);
}

async function loadHome(initial = false) {
  const id = ++request, h = selectedHome();
  days = null;
  plots.hidden = time.disabled = true;
  $("#status").textContent = "Loading";
  const wanted = initial ? query.get("month") : month.value;
  month.replaceChildren(...h.months.map(m => new Option(months[m-1],m)));
  month.value = h.months.map(String).includes(wanted) ? wanted : h.months.includes(6) ? 6 : h.months[0];
  const initialMonth = month.value, initialKind = kind();
  $("#facts").textContent = `${h.id}, ${h.city}.` +
    (h.solar ? " Solar or net meter: load is total use, not grid import." : "") +
    (h.low_coverage ? " Under half its days are usable." : "") +
    (h.supply_cut_share ? ` ${(100*h.supply_cut_share).toFixed(h.supply_cut_share < .0005 ? 2 : 1)}% of its minutes fall in likely supply cuts, counted as zero.` : "");
  let result;
  try {
    const response = await fetch(`/data/homes/${h.id}.json`);
    if (!response.ok) throw new Error();
    result = await response.json();
  } catch {
    if (id === request) $("#status").textContent = failure;
    return;
  }
  if (id !== request) return;
  days = result;
  $("#status").textContent = "";
  plots.hidden = time.disabled = false;
  const unchanged = month.value === initialMonth && kind() === initialKind;
  update(initial && unchanged ? query.get("hour") : null);
  save();
}

try {
  const response = await fetch("/data/homes/profiles.json");
  if (!response.ok) throw new Error();
  data = await response.json();
} catch {
  $("#status").textContent = failure;
}
if (data) {
  for (const city of Object.keys(data.cities)) {
    const group = document.createElement("optgroup");
    group.label = city;
    for (const h of data.households.filter(h => h.city === city)) group.append(new Option(h.id,h.id));
    home.append(group);
  }
  for (let h=0; h<24; h++) time.add(new Option(hour(h),h));
  home.value = query.get("home");
  if (!home.value) home.value = "H012";
  if (query.get("day") === "peak") $("input[value=peak]").checked = true;
  home.disabled = month.disabled = $("fieldset").disabled = false;
  home.onchange = () => loadHome();
  month.onchange = $("fieldset").onchange = () => { if (days) { update(); save(); } };
  time.onchange = () => { draw(); save(); };
  responsive(draw);
  loadHome(true);
}
