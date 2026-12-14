// Builds the presentation draft (bijli-viz.pptx) from the slide charts in figures/slides and the
// script in docs/Presentation_Outline.md. Once the deck is edited in PowerPoint, the .pptx is the source.
// Run from this folder: npm install, then npm run build.

const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const SLIDES = path.join(ROOT, "figures", "slides");
const FIGURES = path.join(ROOT, "figures");
const OUTLINE = path.join(ROOT, "docs", "Presentation_Outline.md");

const NIGHT = "152238";
const NIGHT_TEXT = "AEB8C8";
const RING = "3D4C66";
const INK = "191919";
const MUTED = "666666";
const BLUE = "257DE0";
const ORANGE = "F47230";
const HEAD = "Bahnschrift SemiBold";
const FIGURE_FONT = "Bahnschrift";
const SOURCE = "Source: REWD-P (LUMS Energy Institute).";
// Theme colours, so colours picked while editing in PowerPoint match the charts (scripts/analysis_common.py).
const THEME_COLORS = { dk1: INK, lt1: "FFFFFF", dk2: NIGHT, lt2: "F2F4F7", accent1: BLUE, accent2: ORANGE,
  accent3: "00B894", accent4: "F2A600", accent5: "EE7FAC", accent6: "008A17", hlink: BLUE, folHlink: "1B64BE" };

// Speaker notes: the quoted lines of each "### " section of the outline's script, in slide order.
function scriptNotes() {
  const text = fs.readFileSync(OUTLINE, "utf8").replace(/\r\n/g, "\n");
  const script = text.split("\n## Script\n")[1].split("\n## Questions to give other groups")[0];
  return script.split(/\n### /).slice(1).map((section) => section.split("\n").slice(1)
    .filter((line) => line.trim() && !line.startsWith("Source"))
    .join("\n\n").replace(/"/g, "").trim());
}

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.author = "Ahsan Adil, Maryam Riaz, Jawad Alam";
pres.title = "When Pakistan's homes peak";
pres.theme = { headFontFace: HEAD, bodyFontFace: "Calibri" };

pres.defineSlideMaster({
  title: "Night",
  background: { color: NIGHT },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.7, w: 6.4, h: 2.2, fontFace: HEAD,
    fontSize: 46, color: "FFFFFF", align: "left", valign: "bottom", margin: 0 }, text: "" } }],
});
pres.defineSlideMaster({
  title: "Chart",
  background: { color: "FFFFFF" },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.4, w: 12.33, h: 0.65, fontFace: HEAD,
    fontSize: 28, color: INK, align: "left", valign: "top", margin: 0 }, text: "" } }],
  slideNumber: { x: 12.33, y: 7.0, w: 0.5, h: 0.3, fontFace: "Calibri", fontSize: 10, color: MUTED, align: "right" },
});

// A segment from (x1, y1) to (x2, y2) as a line shape.
function segment(slide, x1, y1, x2, y2, color, width) {
  slide.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1),
    h: Math.abs(y2 - y1), flipH: (x2 < x1) !== (y2 < y1), line: { color, width } });
}

// A 24-hour dial with midnight at the top. Hours are placed clockwise, 15 degrees each.
function point(cx, cy, r, hour) {
  const a = (hour / 24) * 2 * Math.PI;
  return [cx + r * Math.sin(a), cy - r * Math.cos(a)];
}

function dial(slide, cx, cy, r, { markers = [], band = null, hourLabels = true, ring = RING, labelColor = NIGHT_TEXT,
  surface = NIGHT, small = false } = {}) {
  slide.addShape(pres.shapes.OVAL, { x: cx - r, y: cy - r, w: 2 * r, h: 2 * r, line: { color: ring, width: small ? 1.5 : 2 },
    fill: { type: "none" }, objectName: "Dial" });
  if (band) {
    // PowerPoint measures arc angles clockwise from 3 o'clock; a clock hour sits at 15 * hour - 90 degrees.
    const [from, to] = band.map((hour) => (15 * hour - 90 + 360) % 360);
    slide.addShape(pres.shapes.BLOCK_ARC, { x: cx - r * 1.12, y: cy - r * 1.12, w: 2.24 * r, h: 2.24 * r,
      angleRange: [from, to], arcThicknessRatio: 0.2, fill: { color: ORANGE, transparency: 55 }, line: { type: "none" },
      objectName: "Ramadan band" });
  }
  for (let hour = 0; hour < 24; hour += 1) {
    const major = hour % 3 === 0;
    const [x1, y1] = point(cx, cy, r, hour);
    const [x2, y2] = point(cx, cy, r * (major ? 0.88 : 0.93), hour);
    segment(slide, x1, y1, x2, y2, ring, major ? 1.5 : 0.75);
  }
  if (hourLabels) {
    for (const hour of [0, 6, 12, 18]) {
      const [x, y] = point(cx, cy, r + (small ? 0.2 : 0.3), hour);
      slide.addText(String(hour).padStart(2, "0"), { x: x - 0.3, y: y - 0.15, w: 0.6, h: 0.3, align: "center",
        valign: "middle", fontFace: "Calibri", fontSize: small ? 10 : 12, color: labelColor, margin: 0, isTextBox: true });
    }
  }
  const size = small ? 0.2 : 0.32;
  for (const { hour, color } of markers) {
    const [x, y] = point(cx, cy, r, hour);
    slide.addShape(pres.shapes.OVAL, { x: x - size / 2, y: y - size / 2, w: size, h: size, fill: { color },
      line: { color: surface, width: small ? 1.5 : 2.5 }, objectName: `Marker ${hour}:00` });
  }
}

// Label inside the dial for one marker: the hour in the figure font, the meaning underneath.
function dialLabel(slide, x, y, hour, meaning, align) {
  slide.addText([
    { text: hour, options: { fontFace: FIGURE_FONT, fontSize: 20, color: "FFFFFF", breakLine: true } },
    { text: meaning, options: { fontFace: "Calibri", fontSize: 13, color: NIGHT_TEXT } },
  ], { x: align === "right" ? x - 2.2 : x, y, w: 2.2, h: 0.65, align, valign: "middle", margin: 0, isTextBox: true });
}

function bigDial(slide) {
  const cx = 9.85;
  const cy = 3.75;
  const r = 2.25;
  dial(slide, cx, cy, r, { markers: [{ hour: 21, color: BLUE }, { hour: 1, color: ORANGE }, { hour: 4, color: ORANGE }] });
  dialLabel(slide, cx - 0.35, cy - 1.45, "21:00", "winter peak", "right");
  dialLabel(slide, cx + 0.2, cy - 1.75, "01:00", "summer peak", "left");
  dialLabel(slide, cx + 0.55, cy - 0.65, "04:00", "Ramadan, sehri", "left");
}

function chartSlide(title, image, notes, { y = 1.35, h = 5.0, alt }) {
  const slide = pres.addSlide({ masterName: "Chart", sectionTitle: "Talk" });
  slide.addText(title, { placeholder: "title" });
  slide.addImage({ path: path.join(SLIDES, image), x: 0.5, y, w: 12.3, h, altText: alt });
  slide.addNotes(notes);
  return slide;
}

function backupSlide(title, notes) {
  const slide = pres.addSlide({ masterName: "Chart", sectionTitle: "Backup" });
  slide.addText(title, { placeholder: "title" });
  slide.addNotes(notes);
  return slide;
}

function sideNote(slide, x, text) {
  slide.addText(text, { x, y: 1.35, w: 12.83 - x, h: 2.4, fontFace: "Calibri", fontSize: 16, color: INK, valign: "top",
    margin: 0, isTextBox: true, paraSpaceAfter: 8 });
}

function imageSize(file) {
  const buffer = fs.readFileSync(file);
  return { w: buffer.readUInt32BE(16), h: buffer.readUInt32BE(20) };
}

const notes = scriptNotes();
if (notes.length !== 8) throw new Error(`Expected 8 script sections in the outline, found ${notes.length}`);

// Title
pres.addSection({ title: "Talk" });
{
  const slide = pres.addSlide({ masterName: "Night", sectionTitle: "Talk" });
  slide.addText("When Pakistan's homes peak", { placeholder: "title" });
  slide.addText([
    { text: "Minute-by-minute electricity in 59 homes,", options: { breakLine: true } },
    { text: "July 2023 to November 2024" },
  ], { x: 0.7, y: 4.1, w: 6.4, h: 0.8, fontFace: "Calibri", fontSize: 20, color: NIGHT_TEXT, valign: "top", margin: 0,
    isTextBox: true });
  slide.addText([
    { text: "Ahsan Adil, Maryam Riaz, Jawad Alam", options: { fontSize: 16, color: "FFFFFF", breakLine: true } },
    { text: "DS-366 Data Visualization, NUST SEECS", options: { fontSize: 14, color: NIGHT_TEXT } },
  ], { x: 0.7, y: 5.55, w: 6.4, h: 0.7, fontFace: "Calibri", valign: "top", margin: 0, isTextBox: true });
  slide.addText("Data: REWD-P, LUMS Energy Institute", { x: 0.7, y: 6.75, w: 6.4, h: 0.3, fontFace: "Calibri",
    fontSize: 11, color: NIGHT_TEXT, margin: 0, isTextBox: true });
  bigDial(slide);
  slide.addNotes(notes[0]);
}

chartSlide("59 homes, 6 cities, a reading every minute", "overview.png", notes[1],
  { alt: "Monitoring period of each of the 59 homes, grouped by city, July 2023 to November 2024" });

{
  const slide = chartSlide("Three times the data misled us", "copied_days.png", notes[2], { y: 1.35, h: 4.1,
    alt: "H039's load in 15 to 26 May and 15 to 26 August 2024 drawn on one axis: the lines coincide exactly, then split" });
  const columns = [
    ["H039, Multan", "The same 12 days appear in May and in August"],
    ["Karachi", "Its rain-linked gaps came from one broken meter export (H018)"],
    ["Skardu", "Its weather file gives January highs of 15.7 °C"],
  ];
  columns.forEach(([name, text], index) => {
    slide.addText([
      { text: name, options: { fontFace: HEAD, fontSize: 18, color: INK, breakLine: true } },
      { text, options: { fontFace: "Calibri", fontSize: 15, color: INK } },
    ], { x: 0.5 + index * 4.2, y: 5.75, w: 3.9, h: 1.0, valign: "top", margin: 0, isTextBox: true, paraSpaceAfter: 4,
      objectName: `Finding ${index + 1}` });
  });
}

chartSlide("Peaks move: past midnight in summer, before dawn in Ramadan", "daily_timing.png", notes[3],
  { alt: "Typical home's day, noon to noon. Winter peaks at 21:00, summer at 01:00; in Ramadan's first week 04:00 rises" });
chartSlide("Hot days push homes to 1.6–2.4 times their normal day", "weather_association.png", notes[4],
  { alt: "Load relative to each home's median day against temperature, five cities; hottest bins 1.55 to 2.37 times" });
chartSlide("Hourly data hides a third of every peak", "reduction_comparison.png", notes[5],
  { alt: "One day of minute readings against hourly means, and the share of the minute peak kept by each window" });

// Actions
{
  const slide = pres.addSlide({ masterName: "Chart", sectionTitle: "Talk" });
  slide.addText("What planners should check", { placeholder: "title" });
  const rows = [
    ["Timing", "Test peak-hour windows and load-shedding schedules against midnight in summer and 03:00–05:00 in Ramadan."],
    ["Heat", "Treat a heat forecast as a demand forecast."],
    ["Metering", "Store smart-meter data at 15 minutes or finer."],
  ];
  const top = 1.45;
  const step = 1.5;
  rows.forEach(([name, text], index) => {
    slide.addText([
      { text: name, options: { fontFace: HEAD, fontSize: 22, color: INK, breakLine: true } },
      { text, options: { fontFace: "Calibri", fontSize: 17, color: INK } },
    ], { x: 3.1, y: top + index * step, w: 9.7, h: 1.2, valign: "middle", margin: 0, isTextBox: true, paraSpaceAfter: 4,
      objectName: `Action ${name}` });
  });
  dial(slide, 1.55, top + 0.6, 0.5, { markers: [{ hour: 1, color: ORANGE }], band: [3, 5], ring: "9AA5B5",
    labelColor: MUTED, surface: "FFFFFF", small: true });
  const figures = [["1.6–2.4×", top + step], ["15 min", top + 2 * step]];
  figures.forEach(([text, y]) => slide.addText(text, { x: 0.5, y, w: 2.3, h: 1.2, align: "center", valign: "middle",
    fontFace: FIGURE_FONT, fontSize: 32, color: INK, margin: 0, isTextBox: true }));
  slide.addText("59 monitored homes, not a national sample. Associations, not causes.", { x: 0.5, y: 6.45, w: 12.33,
    h: 0.4, fontFace: "Calibri", fontSize: 15, color: MUTED, margin: 0, isTextBox: true });
  slide.addNotes(notes[6]);
}

// Closing
{
  const slide = pres.addSlide({ masterName: "Night", sectionTitle: "Talk" });
  slide.addText("Plan for the minute, not the hour", { placeholder: "title" });
  slide.addText("Home demand peaks at midnight in summer and before dawn in Ramadan, and hourly data hides a third of each peak.",
    { x: 0.7, y: 4.1, w: 6.4, h: 1.2, fontFace: "Calibri", fontSize: 20, color: NIGHT_TEXT, valign: "top", margin: 0,
      isTextBox: true });
  slide.addText("Thank you. Questions?", { x: 0.7, y: 5.75, w: 6.4, h: 0.5, fontFace: HEAD, fontSize: 22, color: "FFFFFF",
    margin: 0, isTextBox: true });
  slide.addText("Data: REWD-P, LUMS Energy Institute", { x: 0.7, y: 6.75, w: 6.4, h: 0.3, fontFace: "Calibri",
    fontSize: 11, color: NIGHT_TEXT, margin: 0, isTextBox: true });
  bigDial(slide);
  slide.addNotes(notes[7]);
}

// Backup
pres.addSection({ title: "Backup" });
{
  const slide = backupSlide("Backup: cleaning, before and after",
    "For questions on cleaning. Every number is from the v4 audit in docs/REWD_P_Preprocessing.md.");
  const head = { bold: true, color: INK, fill: { color: "F2F4F7" } };
  const rows = [
    ["Step", "Rows"],
    ["Rows across 69 original electricity files", "35,734,531"],
    ["After removing 10 byte-identical files", "30,707,062"],
    ["Published household-minute rows", "30,376,153"],
    ["Valid readings", "29,227,756"],
    ["Never taken (0 kW, every circuit blank): stored as missing", "427,291"],
    ["Copied days (H039): stored as missing", "34,560"],
    ["Disagreeing readings for one minute: stored as missing", "7,771"],
  ].map((row, index) => row.map((text, column) => ({ text, options: {
    ...(index === 0 ? head : { color: INK }), align: column === 1 ? "right" : "left" } })));
  slide.addTable(rows, { x: 0.5, y: 1.35, w: 9.5, colW: [7.3, 2.2], fontFace: "Calibri", fontSize: 16,
    border: { type: "solid", pt: 0.75, color: "D9DDE3" }, rowH: 0.5, margin: [0.05, 0.12, 0.05, 0.12] });
}
{
  const slide = backupSlide("Backup: supply cuts in Skardu",
    "Question 2: In Skardu, yes. Neighbouring homes drop to zero within two minutes of each other, mostly in winter, with February 2024 the worst month. In the other cities a cut most likely switches the meter off, so it shows up as a blank reading, and we can't tell it apart from other gaps.");
  // Flat-zero minutes by month for Skardu, as printed by scripts/classify_zero_runs.py (release v4).
  const months = ["Jul 23", "Aug 23", "Sep 23", "Oct 23", "Nov 23", "Dec 23", "Jan 24", "Feb 24", "Mar 24", "Apr 24",
    "May 24", "Jun 24", "Jul 24", "Aug 24", "Sep 24", "Oct 24", "Nov 24"];
  const minutes = [9611, 17418, 19962, 33453, 48626, 76094, 67600, 89450, 45684, 27537, 19852, 11340, 8118, 2507, 2430,
    854, 1785];
  slide.addChart(pres.charts.BAR, [{ name: "Flat-zero minutes", labels: months, values: minutes }], {
    x: 0.5, y: 1.25, w: 12.3, h: 4.8, barDir: "col", chartColors: [BLUE], barGapWidthPct: 40,
    catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
    catAxisLabelFontSize: 12, valAxisLabelFontSize: 12, valAxisLabelFormatCode: "#,##0",
    valGridLine: { color: "E6E6E6", size: 0.75 }, catGridLine: { style: "none" }, showLegend: false,
    showValAxisTitle: true, valAxisTitle: "Minutes at flat zero", valAxisTitleColor: MUTED, valAxisTitleFontSize: 12,
    valAxisTitleFontFace: "+mn-lt" });
  slide.addText(`Flat zero: the meter ran and every circuit read 0. Most Skardu homes stop in July 2024. ${SOURCE}`,
    { x: 0.5, y: 6.3, w: 12.33, h: 0.35, fontFace: "Calibri", fontSize: 12, color: MUTED, margin: 0, isTextBox: true });
}
function imageBackup(title, notesText, file, note, alt) {
  const slide = backupSlide(title, notesText);
  const { w, h } = imageSize(file);
  const height = 5.5;
  const width = (height * w) / h;
  slide.addImage({ path: file, x: 0.5, y: 1.25, w: width, h: height, altText: alt });
  sideNote(slide, 0.5 + width + 0.4, note);
}
imageBackup("Backup: when hourly averaging hides the most",
  "Follow-ups on the hourly-data slide.", path.join(FIGURES, "reduction", "peak_loss_heatmap.png"),
  "Hourly averaging hides the most on winter daytime hours (about 50%) and the least on summer nights (about 19%).",
  "Median peak loss by hour of day and month");
imageBackup("Backup: homes compared", "Follow-ups on the heat slide (homes differ about 45-fold; air conditioners).",
  path.join(FIGURES, "household_comparison", "household_comparison.png"),
  "A home's typical daily load runs from 0.05 kW (H059) to 2.09 kW (H012), about 45-fold. Air conditioners have the strongest rank correlation with load (0.62).",
  "Median daily load of each home by city, and load against the number of air conditioners");
imageBackup("Backup: which days are usable", "Questions on gaps and missing data.",
  path.join(FIGURES, "coverage", "coverage.png"),
  "18,781 household-days (87.4%) have at least 20 usable hours. Missing readings are gaps, never zeros.",
  "Usable, partial and missing days for each home");

// pptxgenjs cannot write theme colours, and it writes folder entries into the ZIP, which can stop the file opening
// through cloud services. The package is copied without them, with the palette above as the theme's colours.
async function save(file) {
  const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));
  const source = await JSZip.loadAsync(await pres.write({ outputType: "nodebuffer" }));
  const output = new JSZip();
  const slots = ["dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink",
    "folHlink"];
  const scheme = '<a:clrScheme name="bijli-viz">' +
    slots.map((slot) => `<a:${slot}><a:srgbClr val="${THEME_COLORS[slot]}"/></a:${slot}>`).join("") + "</a:clrScheme>";
  for (const entry of Object.values(source.files).filter((item) => !item.dir)) {
    let content = await entry.async("nodebuffer");
    if (entry.name === "ppt/theme/theme1.xml") {
      const xml = content.toString("utf8");
      const themed = xml.replace(/<a:clrScheme\b[\s\S]*?<\/a:clrScheme>/, scheme);
      if (themed === xml) throw new Error("No colour scheme found in ppt/theme/theme1.xml");
      content = Buffer.from(themed, "utf8");
    }
    output.file(entry.name, content, { createFolders: false });
  }
  fs.writeFileSync(file, await output.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log(`Wrote ${file}`);
}

save(path.join(__dirname, "bijli-viz.pptx"));
