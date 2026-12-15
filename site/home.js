import {scale, hour, svg, axis, line, path, tooltip, responsive} from "./charts.js";

const $ = selector => document.querySelector(selector);
const motion = matchMedia("(prefers-reduced-motion: reduce)");
const night = "#152238", orange = "#f47230", blue = "#5b9ded";
const noon = values => [...values.slice(12), ...values.slice(0, 13)];
const percent = value => Math.round(100 * value) + "%";
const selected = name => $(`input[name="${name}"]:checked`).value;
const decimal = new Intl.NumberFormat("en", {minimumFractionDigits:2, maximumFractionDigits:2});

function curves(chart, first, second, names, progress) {
  chart.replaceChildren();
  const w = chart.clientWidth, hero = progress !== undefined;
  if (!hero) chart.style.height = Math.max(300, Math.min(innerHeight * .62, w * .74)) + "px";
  const h = chart.clientHeight;
  const x = scale(0, 24, 0, w);
  const bottom = h - (hero ? 36 : 30);
  const top = hero && w < 1100 ? (w < 350 ? 84 : 64) : 4;
  const y = scale(0, hero ? 1.3 : 1.45, bottom, top);
  const points = series => series.map((v, i) => [x(i), y(v)]);
  const current = hero ? first.map((v,i) => v + (second[i] - v) * progress) : second;
  if (hero) {
    path(chart, [...points(current), [w,h], [0,h]], "none", 0, {fill:"#1e3050"});
  } else {
    svg(chart, "rect", {x:x(14.5), width:x(3), height:bottom, fill:"white", opacity:.09});
    line(chart, 0, bottom, w, bottom, "#cbd8ec80");
  }
  line(chart, 0, y(1), w, y(1), "#c3cfe280", 1, "3 6");
  path(chart, points(first), blue, 3, {"stroke-dasharray":"9 5"});
  if (!hero || progress > 0) path(chart, points(current), orange, 4);
  const ticks = hero ? (w < 700 ? [3,9,13,18,21] : [3,6,9,13,15,18,21])
    : (w < 510 ? [4,10,16,22] : [1,4,7,10,13,16,19,22]);
  for (const i of ticks) axis(chart, x(i), h - (hero ? 14 : 6), hour(i + 12));

  if (hero) {
    function mark(i, value, color, season, time, left) {
      line(chart, x(i), y(value), x(i), bottom, color, 2);
      svg(chart, "circle", {cx:x(i), cy:y(value), r:10, fill:color, stroke:night, "stroke-width":3});
      if (!time) return;
      const at = x(i) + (left ? -14 : 14), anchor = left ? "end" : "start";
      const size = Math.max(34, Math.min(68, innerWidth * .046));
      axis(chart, at, h - 52, time, anchor, "big");
      axis(chart, at, h - 58 - size * .86, season, anchor, "key");
    }
    mark(9, first[9], blue, "Winter", "9 pm", true);
    if (progress > 0) {
      const i = 9 + 4 * progress, j = Math.floor(i);
      const value = current[j] + (i - j) * (current[j+1] - current[j]);
      mark(i, value, orange, "Summer", progress === 1 ? "1 am" : "", false);
    }
    const right = w - parseFloat(getComputedStyle($("#night")).paddingRight), base = w < 1100 ? 20 : h - 72;
    axis(chart, right, base, "Median of 52 homes", "end");
    if (w < 350) {
      axis(chart, right, base + 20, "Load against each home's", "end");
      axis(chart, right, base + 40, "average hour (dotted)", "end");
    } else axis(chart, right, base + 20, "Load against each home's average hour (dotted)", "end");
  } else {
    svg(chart, "circle", {cx:x(16), cy:y(second[16]), r:10, fill:orange, stroke:"#233f69", "stroke-width":3});
    axis(chart, x(16), y(second[16])-22, w < 460 ? "4 am" : "First week, 4 am", "middle", "key");
    axis(chart, x(7), y(first[7])-12, w < 460 ? "Week before" : "The week before", "middle", "key");
  }
  tooltip(chart, px => {
    const i = Math.max(0, Math.min(24, Math.round(px / w * 24)));
    return `${hour(i+12)}: ${names[0]} ${decimal.format(first[i])}, ${names[1]} ${decimal.format(second[i])} of average`;
  });
}

function averaging({minutes, kept}) {
  const chart = $("#c3"), win = Number(selected("window"));
  chart.replaceChildren();
  const w = chart.clientWidth, h = Math.max(240, Math.min(430, innerHeight * .39));
  chart.style.height = h + "px";
  const x = scale(0, 1440, 38, w), y = scale(0, 2.4, h-28, 12);
  for (const v of [0,1,2]) {
    line(chart, 38, y(v), w, y(v), "#d5dce8");
    axis(chart, 0, y(v)+5, v === 2 ? "2 kW" : v, "start");
  }
  path(chart, minutes.map((v,i) => v === null ? null : [x(i),y(v)]),
    "#1b64be", win === 1 ? 1.8 : 1.3, {opacity:win === 1 ? 1 : .55});
  if (win > 1) {
    const points = [];
    for (let i = 0; i < minutes.length; i += win) {
      const chunk = minutes.slice(i, i+win).filter(v => v !== null);
      if (!chunk.length) points.push(null);
      else {
        const mean = chunk.reduce((a,b) => a+b) / chunk.length;
        points.push([x(i),y(mean)], [x(i+win),y(mean)]);
      }
    }
    path(chart, points, "#e0590f", 3.5);
  }
  for (let i = 0; i < 24; i += w < 600 ? 6 : 3)
    axis(chart, x(i*60), h-6, hour(i), i ? "middle" : "start");
  $("#say").textContent = win === 1 ? "Minute readings show every spike." :
    `${win === 60 ? "Hourly" : win+"-minute"} averages keep ${percent(kept[win])} of the highest minute in a typical hour.`;
}

function heatmap(loss) {
  const chart = $("#loss"), w = chart.clientWidth;
  chart.replaceChildren();
  const left = 48, top = 38, dx = (w-left)/12, dy = Math.max(14, Math.min(26, innerHeight*.027));
  chart.style.height = top + dy*24 + 32 + "px";
  const months = "January February March April May June July August September October November December".split(" ");
  const color = v => {
    const t = (v-.10)/.45;
    return `rgb(${196-182*t} ${216-155*t} ${242-116*t})`;
  };
  const min = Math.min(...loss.flat()), max = Math.max(...loss.flat());
  axis(chart, w-169, 17, percent(min), "end");
  axis(chart, w, 17, percent(max), "end");
  for (let i=0; i<60; i++)
    svg(chart,"rect",{x:w-160+i*2,y:6,width:2.1,height:12,fill:color(min+(max-min)*i/59)});
  loss.forEach((row,h) => {
    if (h%3 === 0) axis(chart,left-7,top+(h+.5)*dy+5,hour(h),"end");
    row.forEach((value,m) => {
      svg(chart,"rect",{x:left+m*dx+1,y:top+h*dy+1,width:dx-2,height:dy-2,fill:color(value)});
      if (!h) {
        const label = months[m].slice(0,dx < 30 ? 1 : 3), x = left+(m+.5)*dx, y = top+24*dy+18;
        axis(chart,x,y,label);
      }
    });
  });
  for (const [m,h,count,hours] of [[0,9,2,8],[11,9,1,8],[4,0,5,5]])
    svg(chart,"rect",{x:left+m*dx,y:top+h*dy,width:count*dx,height:hours*dy,fill:"none",stroke:"#e0590f","stroke-width":3});
  tooltip(chart,(x,y) => {
    const m = Math.floor((x-left)/dx), h = Math.floor((y-top)/dy);
    if (loss[h]?.[m] != null) return `${months[m]}, ${hour(h)}: ${percent(loss[h][m])} hidden`;
  });
}

function weather(cities) {
  const variable = selected("weather"), dew = variable === "dew";
  $("#heat .note").textContent = `Daily mean ${dew ? "dew point" : "temperature"} in °C. Line: median day. Band: middle half of days. 50 homes; Skardu's weather file was unreliable.`;
  $(".five").replaceChildren();
  for (const [city, data] of Object.entries(cities)) {
    const bins = data[variable], last = bins.at(-1);
    const chart = svg($(".five"), "svg", {role:"img",
      "aria-label":`${city}: median load is ${last[1].toFixed(2)} times normal at ${last[0]-1} to ${last[0]+1} °C ${dew ? "dew point" : "temperature"}.`});
    const w = chart.clientWidth, h = innerWidth <= 820 ? 170 : Math.max(180, Math.min(300,innerHeight*.33));
    chart.style.height = h + "px";
    const x = dew ? scale(-6,30,0,w) : scale(4,42,0,w);
    const y = scale(0,3.4,h-26,26);
    axis(chart,0,14,city,"start","key");
    line(chart,0,h-26,w,h-26,night);
    line(chart,0,y(1),w,y(1),night+"99",1,"3 5");
    const runs = [[]];
    bins.forEach((row,i) => {
      if (i && row[0]-bins[i-1][0] > 2) runs.push([]);
      runs.at(-1).push(row);
    });
    for (const run of runs) {
      const points = column => run.map(row => [x(row[0]),y(row[column])]);
      path(chart,[...points(3),...points(2).reverse()],"none",0,{fill:night,opacity:.17});
      path(chart,points(1),night,3.5);
      if (run.length === 1) svg(chart,"circle",{cx:x(run[0][0]),cy:y(run[0][1]),r:3,fill:night});
    }
    svg(chart,"circle",{cx:x(last[0]),cy:y(last[1]),r:6,fill:night});
    const at = Math.min(w-23,x(last[0])+4);
    const nearby = bins.filter(row => x(row[0]) >= at-30).map(row => y(row[1]));
    const labelY = bins.at(-2)[1] > last[1] && Math.max(...nearby)+32 < y(1)
      ? Math.max(...nearby)+26 : Math.min(...nearby)-15;
    axis(chart,at,labelY,last[1].toFixed(2)+"×","middle","key");
    for (const tick of dew ? [0,10,20] : [10,20,30,40])
      axis(chart,Math.min(w-9,x(tick)),h-6,tick);
    tooltip(chart,px => {
      const bin = bins.find(row => Math.abs(x(row[0])-px) <= x(1)-x(0));
      if (!bin) return;
      const [centre,median,,,days,homes] = bin;
      return `${centre-1} to ${centre+1} °C: ${median.toFixed(2)} times normal, ${days} days from ${homes} homes`;
    });
  }
}

function households(homes) {
  const chart = $("#dots"), w = chart.clientWidth, group = selected("group"), ac = group === "ac";
  const rows = [...new Set(homes.map(d => d[group]).filter(v => v !== null))];
  if (ac) rows.sort((a,b) => b-a);
  const left = ac ? 28 : 84, x = scale(0,2.1,left,w-12);
  const ordered = [...homes].sort((a,b) => a.kw-b.kw);
  const low = ordered[0], high = ordered.at(-1);
  const axes = chart.querySelector("g") || svg(chart,"g");
  axes.replaceChildren();
  const positions = new Map(), labels = new Map();
  let top = 14;
  for (const row of rows) {
    const placed = [];
    // Try the centre first, then alternate above and below occupied positions.
    for (const d of ordered.filter(d => d[group] === row)) {
      let offset = 0;
      while (placed.some(p => Math.hypot(x(p.kw)-x(d.kw),p.offset-offset) < 16))
        offset = offset <= 0 ? 16-offset : -offset;
      placed.push({...d,offset});
    }
    const min = Math.min(...placed.map(p => p.offset)), max = Math.max(...placed.map(p => p.offset));
    const space = Math.max(Math.min(1,innerHeight/900)*(ac ? 34 : 50), max-min+(innerHeight < 860 && innerWidth > 820 ? 18 : 26));
    const mid = top + (space-min-max)/2;
    axis(axes,left-12,mid+5,row,"end");
    line(axes,left,mid,w-6,mid,"#d5dce8");
    for (const p of placed) positions.set(p.id,mid+p.offset);
    top += space;
    for (const p of placed) {
      if (p.id === low.id || p.id === high.id) {
        labels.set(p.id,top+10-positions.get(p.id));
        top += 20;
      }
    }
  }
  chart.style.height = top+30+"px";
  for (let v=0;v<=2;v+=w<440 ? 1 : .5)
    axis(axes,x(v),top+18,v===2 ? "2 kW" : v,v===2 ? "end" : "middle");
  for (const d of homes) {
    const extreme = d === low || d === high;
    const color = extreme ? "#e0590f" : "#1b64be";
    let link = chart.querySelector(`#${d.id}`);
    if (!link) {
      link = svg(chart,"a",{id:d.id,href:"/explore/?home="+d.id,tabindex:-1});
      const attrs = {fill:d.low_coverage ? "white" : color,stroke:color,"stroke-width":2};
      if (d.solar) svg(link,"polygon",{...attrs,points:"0,-7 7,0 0,7 -7,0"});
      else svg(link,"circle",{...attrs,r:5});
      if (extreme) axis(link,0,26,`${d.id}, ${d === low ? d.kw : d.kw.toFixed(2)} kW`,d === high ? "end" : "start","key");
    }
    const visible = positions.has(d.id);
    if (extreme && visible) link.querySelector("text").setAttribute("y",labels.get(d.id));
    link.style.opacity = visible ? 1 : 0;
    link.style.pointerEvents = visible ? "auto" : "none";
    if (visible) link.style.transform = `translate(${x(d.kw)}px,${positions.get(d.id)}px)`;
  }
  function nearest(px,py) {
    let distance = 22, closest;
    for (const d of homes) {
      const delta = Math.hypot(px-x(d.kw),py-positions.get(d.id));
      if (delta < distance) { distance = delta; closest = d; }
    }
    return closest;
  }
  tooltip(chart,(px,py) => {
    const d = nearest(px,py);
    if (!d) return;
    const count = d.ac === null ? "air conditioners not recorded" :
      `${d.ac} air conditioner${d.ac === 1 ? "" : "s"}`;
    return `${d.id}, ${d.city}: ${d === low ? d.kw : d.kw.toFixed(2)} kW, ${count}`;
  });
  chart.onmousemove = event => {
    const box = chart.getBoundingClientRect();
    chart.style.cursor = nearest(event.clientX-box.left,event.clientY-box.top) ? "pointer" : "default";
  };
  chart.onclick = event => {
    if (event.target.closest("a")) return;
    const box = chart.getBoundingClientRect();
    const d = nearest(event.clientX-box.left,event.clientY-box.top);
    if (d) location.href = "/explore/?home="+d.id;
  };
  chart.setAttribute("aria-label",ac ? "58 homes, rank correlation between air conditioners and load 0.62." :
    "Daily load ranges from 0.047 to 2.09 kW, a 45-fold difference.");
  $("#homes .note").textContent = (ac ? "58 homes; the count for H012 is not recorded. Rank correlation 0.62." : "59 homes.") +
    " Diamond: solar. Hollow: under half the days usable. Pick a dot to open that home.";
}

function story(data) {
  const {season, ramadan} = data.timing;
  let progress = motion.matches ? 1 : 0;
  const hero = () => curves($("#c1"),noon(season.winter),noon(season.summer),["winter","summer"],progress);
  const controls = {
    window: () => averaging(data.averaging),
    weather: () => weather(data.weather.cities),
    group: () => households(data.homes)
  };
  for (const [name,draw] of Object.entries(controls))
    $(`input[name="${name}"]`).closest("fieldset").onchange = draw;
  responsive(() => {
    hero();
    curves($("#c2"),noon(ramadan.before),noon(ramadan.first),["week before","first week"]);
    heatmap(data.heatmap.loss);
    Object.values(controls).forEach(draw => draw());
  });
  if (motion.matches) return;
  const start = performance.now()+700;
  requestAnimationFrame(function frame(now) {
    const k = motion.matches ? 1 : Math.min(1,Math.max(0,(now-start)/1500));
    progress = k < .5 ? 4*k**3 : 1-((-2*k+2)**3)/2;
    hero();
    if (k < 1) requestAnimationFrame(frame);
  });
}

try {
  const response = await fetch("/data/story.json");
  if (!response.ok) throw new Error("Story unavailable");
  story(await response.json());
} catch {
  document.querySelectorAll("fieldset,#say").forEach(node => node.remove());
  document.querySelectorAll("svg[role=img],.five").forEach(node => {
    const message = document.createElement("p");
    message.textContent = "This chart could not load. Reload the page to try again.";
    node.replaceWith(message);
  });
}
