import {axis, svg, path, powerAxes, responsive, tooltip, failure, blue, orange} from "./charts.js";

const day = 86400000;
const dateFormat = new Intl.DateTimeFormat("en-GB",{day:"numeric",month:"long",year:"numeric",timeZone:"UTC"});
const monthFormat = new Intl.DateTimeFormat("en-GB",{month:"short",year:"numeric",timeZone:"UTC"});

function coverage({start,homes,states}) {
  const canvas = document.querySelector("canvas"), ctx = canvas.getContext("2d");
  const width = canvas.clientWidth, height = canvas.clientHeight;
  const count = homes[0].days.length, left = 82, bottom = height-30;
  const first = Date.parse(start);
  const palette = {usable:"#5b9ded",partial:"#f2a600",long_zero:"#ec4647",gap:"#7d8aa3",not_monitored:"#21314a"};
  const names = {usable:"usable",partial:"partial",long_zero:"near zero for a day",gap:"no readings",not_monitored:"outside monitoring"};
  // Round shared boundaries in device pixels to avoid seams between dates.
  const ratio = devicePixelRatio;
  canvas.width = Math.round(width*ratio);
  canvas.height = Math.round(height*ratio);
  const x = i => Math.round(ratio*(left+i*(width-left)/count));
  const y = i => Math.round(ratio*bottom*i/homes.length);
  ctx.font = `500 ${15*ratio}px Barlow, sans-serif`;
  ctx.textBaseline = "middle";
  let group = 0;
  homes.forEach(({days,city},i) => {
    const last = homes[i+1]?.city !== city;
    for (let j=0; j<count; j++) {
      ctx.fillStyle = palette[states[days[j]]];
      ctx.fillRect(x(j),y(i),x(j+1)-x(j),y(i+1)-y(i)-(last ? Math.round(3*ratio) : 1));
    }
    if (last) {
      ctx.fillStyle = "#fff";
      ctx.fillText(city,0,(y(group)+y(i+1))/2);
      group = i+1;
    }
  });
  ctx.fillStyle = "#c3cfe2";
  const ticks = [];
  for (let i=0; i<count; i++) {
    const date = new Date(first+i*day);
    if (date.getUTCDate() === 1) ticks.push([x(i),monthFormat.format(date)]);
  }
  const stride = Math.ceil((ticks.length-1)/Math.max(1,Math.floor((width-left-60)/74)));
  ctx.textAlign = "center";
  ticks.forEach(([pos,label],i) => {
    if (i%stride && i !== ticks.length-1) return;
    if (i && i !== ticks.length-1 && ticks.at(-1)[0]-pos < 68*ratio) return;
    ctx.fillRect(pos,y(homes.length),1,5*ratio);
    ctx.fillText(label,Math.min(pos,canvas.width-34*ratio),canvas.height-11*ratio);
  });
  tooltip(canvas,(px,py) => {
    const home = homes[Math.floor(py/bottom*homes.length)];
    const i = Math.floor((px-left)/(width-left)*count);
    if (!home || i<0 || i>=count) return;
    return `${home.id}, ${home.city}, ${dateFormat.format(first+i*day)}: ${names[states[home.days[i]]]}`;
  });
}

function copied({first_day,may,august}) {
  const chart = document.querySelector("#copied"), n = may.length/24;
  const {x,y,bottom} = powerAxes(chart,n,[...may,...august],6,42);
  const start = 15-first_day, end = 27-first_day;
  svg(chart,"rect",{x:x(start),width:x(end)-x(start),height:bottom,fill:blue,opacity:.08});
  axis(chart,x((start+end)/2),23,"identical");
  for (const [values,color,dash] of [[may,blue,"none"],[august,orange,"6 5"]]) {
    path(chart,values.map((v,i) => v === null ? null : [x((i+.5)/24),y(v)]),
      color,2.5,{"stroke-dasharray":dash});
  }
  for (let i=0; i<n; i++) {
    if (chart.clientWidth < 580 && ![12,15,18,21,24,26,29].includes(first_day+i)) continue;
    axis(chart,x(i+.5),bottom+23,first_day+i);
  }
}

let quality;
try {
  const response = await fetch("/data/quality.json");
  if (!response.ok) throw new Error();
  quality = await response.json();
} catch {
  for (const figure of document.querySelectorAll("figure")) figure.textContent = failure;
}
if (quality) responsive(() => {
  coverage(quality.coverage);
  copied(quality.copied);
});
