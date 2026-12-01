"""Turn data/<date>.json files into static pages in site/. Open site/index.html in a browser.

The data is embedded in each page, so it works by double-clicking the file (no server needed).
"""
import json
from pathlib import Path

import config

ROOT = Path(__file__).parent
DATA_DIR, SITE_DIR = ROOT / "data", ROOT / "site"

TEMPLATE = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Noticias Fáciles · __DATE__</title>
<style>
  :root { --ink:#1d1b18; --paper:#faf7f1; --muted:#6b645a; --line:#e4ddd0; --accent:#b4381f; --hl:#fdeaa8; --card:#fff; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--paper); color:var(--ink); font:17px/1.65 Georgia, "Times New Roman", serif; }
  header { border-bottom:3px double var(--ink); padding:28px 20px 14px; text-align:center; }
  header h1 { margin:0; font-size:44px; letter-spacing:-1px; }
  header h1 span { color:var(--accent); }
  .meta { font:13px/1.4 system-ui, sans-serif; color:var(--muted); margin-top:6px; display:flex; gap:14px; justify-content:center; flex-wrap:wrap; align-items:center; }
  select, button { font:13px system-ui, sans-serif; }
  .toolbar { position:sticky; top:0; z-index:5; background:var(--paper); border-bottom:1px solid var(--line); padding:10px 20px; display:flex; gap:8px; flex-wrap:wrap; justify-content:center; align-items:center; }
  .chip { border:1px solid var(--ink); background:transparent; border-radius:999px; padding:4px 12px; cursor:pointer; }
  .chip.on { background:var(--ink); color:var(--paper); }
  .toggle { margin-left:12px; font:13px system-ui, sans-serif; display:flex; gap:6px; align-items:center; cursor:pointer; }
  main { max-width:820px; margin:0 auto; padding:24px 20px 80px; }
  .topic-head { font:600 12px system-ui, sans-serif; letter-spacing:2px; text-transform:uppercase; color:var(--accent); border-bottom:1px solid var(--line); margin:36px 0 12px; padding-bottom:4px; }
  article { background:var(--card); border:1px solid var(--line); border-radius:6px; padding:22px 24px; margin-bottom:18px; }
  article h2 { margin:0 0 4px; font-size:25px; line-height:1.25; }
  .src { font:12px system-ui, sans-serif; color:var(--muted); display:flex; gap:10px; flex-wrap:wrap; align-items:center; margin-bottom:12px; }
  .src a { color:var(--muted); }
  .badge { border-radius:4px; padding:1px 7px; font-weight:600; cursor:help; }
  .good { background:#dcefdc; color:#235c23; } .ok { background:#fbefc9; color:#7a5a00; } .bad { background:#f7d6cf; color:#8a2a17; }
  .text { font-size:19px; }
  .s { border-radius:3px; padding:1px 0; position:relative; transition:background .12s; }
  .s:hover { background:var(--hl); }
  .w { cursor:pointer; border-radius:2px; }
  .w:hover { text-decoration:underline dotted var(--accent); text-underline-offset:4px; }
  .w.active { background:var(--accent); color:#fff; }
  #pop { display:none; position:fixed; z-index:20; width:280px; background:#fff; border:1px solid var(--line); border-top:3px solid var(--accent);
         border-radius:6px; box-shadow:0 10px 28px rgba(0,0,0,.18); padding:12px 14px; font:14px/1.45 system-ui, sans-serif; }
  #pop.open { display:block; }
  #pop .pw { font:600 18px Georgia, serif; }
  #pop .pl { color:var(--muted); margin-left:6px; }
  #pop .pos { display:inline-block; font-size:11px; text-transform:uppercase; letter-spacing:1px; color:var(--muted); border:1px solid var(--line); border-radius:3px; padding:0 5px; margin:4px 0 6px; }
  #pop .pen { font-size:16px; }
  #pop .pg { color:var(--muted); margin-top:6px; font-size:13px; }
  .tip { display:none; position:absolute; left:0; top:calc(100% + 6px); z-index:10; width:max-content; max-width:min(420px, 80vw);
         background:var(--ink); color:#fff; font:14px/1.45 system-ui, sans-serif; padding:8px 11px; border-radius:6px; box-shadow:0 6px 18px rgba(0,0,0,.2); }
  .s:hover .tip { display:block; }
  .all .en-line { display:block; }
  .en-line { display:none; font:14px/1.45 system-ui, sans-serif; color:var(--muted); margin:2px 0 8px; }
  .all .s .tip { display:none !important; }
  details { margin-top:14px; border-top:1px solid var(--line); padding-top:10px; font:15px/1.5 system-ui, sans-serif; }
  summary { cursor:pointer; font-weight:600; }
  table { border-collapse:collapse; width:100%; margin-top:8px; font-size:14px; }
  td, th { text-align:left; padding:5px 8px; border-bottom:1px solid var(--line); }
  th { color:var(--muted); font-weight:500; }
  .q { margin:12px 0; } .q p { margin:0 0 6px; font-weight:600; }
  .opt { display:block; width:100%; text-align:left; margin:4px 0; padding:6px 10px; border:1px solid var(--line); background:#fff; border-radius:4px; cursor:pointer; font:14px system-ui, sans-serif; }
  .opt.right { background:#dcefdc; border-color:#7cb87c; } .opt.wrong { background:#f7d6cf; border-color:#d9897a; }
  .issues { color:var(--muted); font-size:13px; margin:6px 0 0; padding-left:18px; }
  .hint { text-align:center; font:13px system-ui, sans-serif; color:var(--muted); margin-top:-8px; }
</style>
</head>
<body>
<header>
  <h1>Noticias <span>Fáciles</span></h1>
  <div class="meta">
    <span id="date"></span><span>·</span><span>Nivel <b id="level"></b></span><span>·</span><span id="count"></span>
    <select id="archive" aria-label="Archivo">__ARCHIVE__</select>
  </div>
</header>
<div class="toolbar">
  <div id="chips"></div>
  <label class="toggle"><input type="checkbox" id="showAll"> Mostrar todas las traducciones</label>
</div>
<main id="main">
  <p class="hint">Pasa el cursor sobre una frase para ver la traducción · haz clic en una palabra para ver su significado</p>
</main>
<div id="pop" role="dialog"></div>
<script>
const DATA = __DATA__;
const $ = (s, el=document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));

$("#date").textContent = new Date(DATA.date + "T12:00").toLocaleDateString("es-ES", {weekday:"long", day:"numeric", month:"long", year:"numeric"});
$("#level").textContent = DATA.level;
$("#count").textContent = DATA.articles.length + " noticias";
$("#archive").onchange = e => location.href = e.target.value;

const issueText = i => typeof i === "string" ? i : `[${i.type}] ${i.detail}`;

function badge(ev) {
  if (!ev) return "";
  let scores;
  if (ev.accuracy != null)  // reviewer prompt v2
    scores = [["Exactitud", ev.accuracy], ["Omisiones", ev.omissions], ["Nivel", ev.level_fit], ["Traducción", ev.translation]];
  else if (ev.faithfulness != null)  // reviewer prompt v1
    scores = [["Fidelidad", ev.faithfulness], ["Nivel", ev.level_fit], ["Traducción", ev.translation]];
  else return "";
  const avg = scores.reduce((s, [, v]) => s + v, 0) / scores.length;
  const cls = avg >= 4.3 ? "good" : avg >= 3.3 ? "ok" : "bad";
  const tip = scores.map(([k, v]) => `${k} ${v}/5`).join(" · ") +
              ((ev.issues||[]).length ? " — " + ev.issues.map(issueText).join("; ") : "");
  return `<span class="badge ${cls}" title="${esc(tip)}">Calidad IA ${avg.toFixed(1)}/5</span>`;
}

// Section order on the page; anything else (e.g. older days grouped by topic) goes after.
const SECTION_ORDER = __SECTION_ORDER__;
const groupOf = a => a.section || a.topic;
const orderOf = g => { const i = SECTION_ORDER.indexOf(g); return i === -1 ? 99 : i; };

// Wrap each word that has a glossary entry in a clickable span (same letter rule as pipeline.py).
function wordify(text, glossary, idx) {
  if (!glossary) return esc(text);
  return text.split(/(\p{L}+)/u).map(part =>
    /^\p{L}+$/u.test(part) && glossary[part.toLowerCase()]
      ? `<span class="w" data-a="${idx}" data-k="${esc(part.toLowerCase())}">${esc(part)}</span>`
      : esc(part)).join("");
}

function renderArticle(a, idx) {
  const sentences = a.pairs.map(p =>
    `<span class="s" tabindex="0">${wordify(p.es, a.glossary, idx)}<span class="tip">${esc(p.en || "(sin traducción)")}</span></span> ` +
    `<span class="en-line">${esc(p.en)}</span>`).join("");
  const vocab = (a.vocabulary||[]).map(v =>
    `<tr><td><b>${esc(v.word)}</b></td><td>${esc(v.lemma)}</td><td>${esc(v.en)}</td><td>${esc(v.pos)}</td></tr>`).join("");
  const quiz = (a.questions||[]).map((q, qi) =>
    `<div class="q"><p>${qi+1}. ${esc(q.q)}</p>` +
    q.options.map((o, oi) => `<button class="opt" data-a="${idx}" data-q="${qi}" data-o="${oi}">${esc(o)}</button>`).join("") + `</div>`).join("");
  const allIssues = [...(a.checks||[])];
  return `<article>
    <h2>${esc(a.title_adapted)}</h2>
    <div class="src"><span>${esc(a.source)}</span>${a.link ? `<a href="${esc(a.link)}" target="_blank" rel="noopener">Leer original ↗</a>` : ""}${badge(a.evaluation)}</div>
    <div class="text">${sentences}</div>
    <details><summary>Vocabulario (${(a.vocabulary||[]).length})</summary>
      <table><tr><th>Palabra</th><th>Infinitivo / base</th><th>Inglés</th><th>Tipo</th></tr>${vocab}</table></details>
    <details><summary>Comprensión (${(a.questions||[]).length} preguntas)</summary>${quiz}</details>
    ${allIssues.length ? `<details><summary>Controles automáticos</summary><ul class="issues">${allIssues.map(i=>`<li>${esc(i)}</li>`).join("")}</ul></details>` : ""}
  </article>`;
}

function render(group) {
  const main = $("#main");
  main.querySelectorAll("article, .topic-head").forEach(n => n.remove());
  const groups = {};
  DATA.articles.forEach((a, i) => { const g = groupOf(a); if (!group || g === group) (groups[g] ||= []).push([a, i]); });
  const ordered = Object.entries(groups).sort(([a], [b]) => orderOf(a) - orderOf(b));
  for (const [t, list] of ordered) {
    main.insertAdjacentHTML("beforeend", `<div class="topic-head">${esc(t)}</div>` + list.map(([a, i]) => renderArticle(a, i)).join(""));
  }
}

const topics = [...new Set(DATA.articles.map(groupOf))].sort((a, b) => orderOf(a) - orderOf(b));
$("#chips").innerHTML = `<button class="chip on" data-t="">Todas</button>` + topics.map(t => `<button class="chip" data-t="${esc(t)}">${esc(t)}</button>`).join(" ");
$("#chips").onclick = e => {
  const b = e.target.closest(".chip"); if (!b) return;
  document.querySelectorAll(".chip").forEach(c => c.classList.toggle("on", c === b));
  render(b.dataset.t);
};
$("#showAll").onchange = e => document.body.classList.toggle("all", e.target.checked);

const pop = $("#pop");
function closePop() {
  pop.classList.remove("open");
  document.querySelectorAll(".w.active").forEach(w => w.classList.remove("active"));
}
function openPop(w) {
  const g = DATA.articles[w.dataset.a].glossary[w.dataset.k];
  closePop();
  w.classList.add("active");
  pop.innerHTML = `<div><span class="pw">${esc(w.textContent)}</span>` +
    (g.lemma && g.lemma.toLowerCase() !== w.dataset.k ? `<span class="pl">← ${esc(g.lemma)}</span>` : "") + `</div>` +
    (g.pos ? `<span class="pos">${esc(g.pos)}</span>` : "") +
    `<div class="pen">${esc(g.en)}</div>` +
    (g.grammar ? `<div class="pg">${esc(g.grammar)}</div>` : "");
  pop.classList.add("open");
  const r = w.getBoundingClientRect(), ph = pop.offsetHeight, pw = pop.offsetWidth;
  const left = Math.min(Math.max(8, r.left + r.width / 2 - pw / 2), innerWidth - pw - 8);
  const top = r.top - ph - 10 > 8 ? r.top - ph - 10 : r.bottom + 10;  // above the word if there is room
  pop.style.left = left + "px"; pop.style.top = top + "px";
}
addEventListener("keydown", e => { if (e.key === "Escape") closePop(); });
addEventListener("scroll", closePop, {passive: true});

document.addEventListener("click", e => {
  const w = e.target.closest(".w");
  if (w) { w.classList.contains("active") ? closePop() : openPop(w); return; }
  if (!e.target.closest("#pop")) closePop();
  const o = e.target.closest(".opt");
  if (o) {
    const q = DATA.articles[o.dataset.a].questions[o.dataset.q];
    const correct = Number(o.dataset.o) === q.answer;
    o.classList.add(correct ? "right" : "wrong");
    if (!correct) o.parentElement.querySelectorAll(".opt")[q.answer].classList.add("right");
  }
});

render("");
</script>
</body>
</html>
"""


def build():
    SITE_DIR.mkdir(exist_ok=True)
    files = sorted(DATA_DIR.glob("*.json"), reverse=True)
    if not files:
        raise SystemExit("No data yet. Run: python pipeline.py")
    dates = [f.stem for f in files]
    for f in files:
        data = json.loads(f.read_text(encoding="utf-8"))
        archive = "".join(
            f'<option value="{d}.html"{" selected" if d == f.stem else ""}>{d}</option>' for d in dates
        )
        embedded = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
        page = (TEMPLATE.replace("__SECTION_ORDER__", json.dumps(list(config.SECTIONS), ensure_ascii=False))
                        .replace("__DATA__", embedded)
                        .replace("__ARCHIVE__", archive)
                        .replace("__DATE__", f.stem))
        (SITE_DIR / f"{f.stem}.html").write_text(page, encoding="utf-8")
    latest = (SITE_DIR / f"{dates[0]}.html").read_text(encoding="utf-8")
    (SITE_DIR / "index.html").write_text(latest, encoding="utf-8")
    print(f"Site built: {SITE_DIR / 'index.html'} ({len(files)} day(s))")


if __name__ == "__main__":
    build()
