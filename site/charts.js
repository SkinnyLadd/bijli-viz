export const scale = (min, max, start, end) =>
  value => start + (value - min) / (max - min) * (end - start);

export function hour(h) {
  return (h % 12 || 12) + (h % 24 < 12 ? " am" : " pm");
}

export function svg(parent, tag, attrs = {}, content) {
  const child = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) child.setAttribute(key, value);
  if (content !== undefined) child.textContent = content;
  parent.append(child);
  return child;
}

export function axis(parent, x, y, label, anchor = "middle", style = "") {
  return svg(parent, "text", {x, y, "text-anchor": anchor, class: style}, label);
}

export function line(parent, x1, y1, x2, y2, stroke, width = 1, dash = "") {
  return svg(parent, "line", {x1, y1, x2, y2, stroke,
    "stroke-width": width, "stroke-dasharray": dash || "none"});
}

// A missing point breaks the line until the next observation.
export function path(parent, points, stroke, width, attrs = {}) {
  let d = "", command = "M";
  for (const point of points) {
    if (!point) {
      command = "M";
      continue;
    }
    d += command + point.map(v => v.toFixed(2)).join(",");
    command = "L";
  }
  return svg(parent, "path", {d, stroke, "stroke-width": width, fill: "none",
    "stroke-linejoin": "round", ...attrs});
}

const tip = document.createElement("div");
tip.className = "tip";
document.body.append(tip);
const hide = () => { tip.style.opacity = 0; };
window.addEventListener("scroll", hide, {passive:true});
document.addEventListener("pointerdown", hide, true);

export function tooltip(chart, lookup) {
  function show(event) {
    const box = chart.getBoundingClientRect();
    const message = lookup(event.clientX - box.left, event.clientY - box.top, event.target);
    if (!message) return hide();
    tip.textContent = message;
    const x = Math.max(8, Math.min(innerWidth - tip.offsetWidth - 8, event.clientX - tip.offsetWidth / 2));
    const y = event.clientY - tip.offsetHeight - 16;
    tip.style.transform = `translate(${x}px,${y < 8 ? event.clientY + 16 : y}px)`;
    tip.style.opacity = 1;
  }
  chart.onpointerdown = chart.onpointermove = show;
  chart.onpointerleave = e => { if (e.pointerType !== "touch") hide(); };
  chart.onpointercancel = hide;
}

export function responsive(draw) {
  draw();
  let width = innerWidth, height = innerHeight;
  const fine = matchMedia("(pointer: fine)");
  window.addEventListener("resize", () => {
    // Chromium can briefly collapse the viewport during a full-page capture.
    if (innerWidth <= 1) return;
    if (width === innerWidth && (!fine.matches || height === innerHeight)) return;
    width = innerWidth;
    height = innerHeight;
    draw();
  });
  document.fonts.ready.then(draw);
}

export const blue = "#1b64be", orange = "#e0590f";
export const failure = "This chart could not load. Reload the page to try again.";

export function powerAxes(chart, length, values, right = 6, top = 28) {
  chart.replaceChildren();
  const bottom = chart.clientHeight - 30, end = chart.clientWidth - right;
  const max = Math.max(0, ...values.filter(Number.isFinite)) || 1;
  const unit = 10 ** Math.floor(Math.log10(max / 4));
  const step = [1, 2, 2.5, 5, 10].find(n => n * unit >= max / 4) * unit;
  const ticks = Math.ceil(max / step);
  const x = scale(0, length, 48, end), y = scale(0, step * ticks, bottom, top);
  axis(chart, 0, 13, "kW", "start");
  for (let i = 0; i <= ticks; i++) {
    const v = i * step;
    line(chart, x(0), y(v), end, y(v), "#d5dce8");
    axis(chart, 41, y(v)+5, Number(v.toPrecision(4)), "end");
  }
  return {x, y, bottom, end, top};
}
