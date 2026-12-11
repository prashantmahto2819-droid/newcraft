// Help Center (#/learn): tutorials for the dashboard, the four apps and every tool, in Hindi or English,
// with search, section filter, "Try it" links and the welcome tour. #/learn/<id> opens one tutorial.
import { h, icon, modal } from "../ui.js";
import { getLang } from "../i18n.js";
import { LEARN, SECTIONS, TOUR } from "../data/learn.js";
import { APPS } from "../data/catalog.js";

const L = (hi, en) => (getLang() === "hi" ? hi : en);
const loc = (x) => (getLang() === "hi" ? x.hi : x.en);
const TOUR_KEY = "tulika-tour-done";

// "[[Ctrl+S]]" in tutorial text becomes <kbd>Ctrl+S</kbd>.
const rich = (s) => s.split(/(\[\[[^\]]+\]\])/).map((p) => (p.startsWith("[[") ? h("kbd", p.slice(2, -2)) : p));

const tryLabel = (x) => (x.open.startsWith("#") ? L("आज़माएँ", "Try it") : L("ऐप खोलें", "Open app"));

// The tour: one modal per step; marks itself seen on close.
export function startTour() {
  let i = 0;
  const done = () => { try { localStorage.setItem(TOUR_KEY, "1"); } catch {} };
  const show = () => {
    const [title, text] = loc(TOUR[i]);
    const dots = h("div.tourdots", TOUR.map((_, k) => h("span" + (k === i ? ".on" : ""))));
    const last = i === TOUR.length - 1;
    modal({
      title,
      body: h("div.tour", h("p", text), dots),
      actions: [
        { label: L("छोड़ें", "Skip"), run: done },
        ...(i ? [{ label: L("पीछे", "Back"), run: () => { i--; setTimeout(show); } }] : []),
        { label: last ? L("शुरू करें", "Start") : L("आगे", "Next"), kind: "primary", run: () => { if (last) done(); else { i++; setTimeout(show); } } },
      ],
    });
  };
  show();
}
export function maybeTour() {
  let seen = false;
  try { seen = localStorage.getItem(TOUR_KEY) === "1"; } catch { seen = true; }
  if (!seen) setTimeout(startTour, 400);
}

function article(x) {
  const c = loc(x);
  const app = APPS[x.sec];
  const href = x.open;
  return h("div.view", h("div.page-head", h("div", h("a", { href: "#/learn" }, "← " + L("सभी ट्यूटोरियल", "All tutorials")), h("h1", c.t), h("p.sub", c.d))),
    h("section.card.lesson",
      h("ol.steps", c.steps.map((s) => h("li", rich(s)))),
      c.tips.length ? h("div.tipbox", h("b", L("काम की बात", "Tip")), c.tips.map((s) => h("p", rich(s)))) : null,
      h("div.btnrow", h("a.primary", { href, target: href.startsWith("#") ? null : "_blank", rel: "noopener" }, icon(app ? "box" : "wand", 18), tryLabel(x)))),
    related(x));
}

function related(x) {
  const more = LEARN.filter((y) => y.sec === x.sec && y.id !== x.id).slice(0, 6);
  if (!more.length) return null;
  return h("section", h("h2.cat", L("इसी विषय में और", "More on this")), h("div.tiles", more.map(card)));
}

function card(x) {
  const c = loc(x);
  const color = APPS[x.sec]?.color || (x.sec === "tools" ? "#14b8a6" : "#6366f1");
  return h("a.tile", { href: "#/learn/" + x.id, style: { "--c": color } }, h("b", c.t), h("small", c.d), h("span.badge", L(`${c.steps.length} कदम`, `${c.steps.length} steps`)));
}

export async function render() {
  const id = location.hash.replace(/^#\/?/, "").split("?")[0].split("/")[1];
  const one = id && LEARN.find((x) => x.id === id);
  if (one) return article(one);

  let sec = "all", q = "";
  const list = h("div");
  const draw = () => {
    list.textContent = "";
    const ql = q.trim().toLowerCase();
    const hit = (x) => !ql || [x.hi.t, x.en.t, x.hi.d, x.en.d, ...x.hi.steps, ...x.en.steps].join(" ").toLowerCase().includes(ql);
    let any = false;
    for (const [k, hi, en] of SECTIONS) {
      if (sec !== "all" && sec !== k) continue;
      const items = LEARN.filter((x) => x.sec === k && hit(x));
      if (!items.length) continue;
      any = true;
      list.append(h("section", h("h2.cat", L(hi, en)), h("div.tiles", items.map(card))));
    }
    if (!any) list.append(h("div.empty", h("b", L("इस खोज में कुछ नहीं मिला", "Nothing matches this search"))));
  };
  const chips = h("div.chips", [["all", "सभी", "All"], ...SECTIONS].map(([k, hi, en]) => h("button.chip" + (k === sec ? ".on" : ""), { onclick: (e) => { sec = k; chips.querySelectorAll(".chip").forEach((b) => b.classList.remove("on")); e.currentTarget.classList.add("on"); draw(); } }, L(hi, en))));
  const search = h("input", { type: "search", placeholder: L("ट्यूटोरियल खोजें… (जैसे PDF, पेन, GST)", "Search tutorials… (e.g. PDF, pen, GST)"), "aria-label": L("खोज", "Search"), oninput: (e) => { q = e.target.value; draw(); } });
  draw();
  return h("div.view",
    h("div.page-head", h("div", h("h1", L("सीखें", "Learn")), h("p.sub", L(`${LEARN.length} छोटे ट्यूटोरियल: डैशबोर्ड, चारों ऐप और सारे टूल्स`, `${LEARN.length} short tutorials: the dashboard, all four apps and every tool`))),
      h("button.ghost", { onclick: startTour }, icon("wand", 18), L("स्वागत टूर दोबारा देखें", "Replay welcome tour"))),
    h("div.learnbar", search, chips),
    list);
}
