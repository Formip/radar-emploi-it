var ICONS = {"star": "<path d=\"M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z\"/>", "ext": "<path d=\"M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5\"/>", "copy": "<rect x=\"9\" y=\"9\" width=\"11\" height=\"11\" rx=\"2\"/><path d=\"M5 15V6a2 2 0 0 1 2-2h9\"/>", "share": "<circle cx=\"18\" cy=\"5\" r=\"2.5\"/><circle cx=\"6\" cy=\"12\" r=\"2.5\"/><circle cx=\"18\" cy=\"19\" r=\"2.5\"/><path d=\"M8.2 10.8l7.6-4.4M8.2 13.2l7.6 4.4\"/>", "mail": "<rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"2\"/><path d=\"M3 7l9 6 9-6\"/>", "home": "<path d=\"M4 11l8-7 8 7v8a1 1 0 0 1-1 1h-4v-6h-6v6H5a1 1 0 0 1-1-1z\"/>", "cap": "<path d=\"M2 9l10-5 10 5-10 5zM6 11.5V16c0 1.5 3 3 6 3s6-1.500 6-3v-4.500\"/>", "x": "<path d=\"M6 6l12 12M18 6L6 18\"/>", "check": "<path d=\"M5 12.500l4.500 4.500L19 7\"/>", "pen": "<path d=\"M4 20l4-1L19 8l-3-3L5 16zM14 7l3 3\"/>", "alert": "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M12 7.500v5M12 16v.5\"/>", "down": "<path d=\"M6 9l6 6 6-6\"/>"};
/* ---------- À personnaliser ---------- */
var CONFIG = {
  siteUrl: "https://www.formip.com/",
  newsletterUrl: "https://www.formip.com/pages/le-signal-it",
  callUrl: "https://www.formip.com/pages/reservation-d-appel",
  passUrl: "https://www.formip.com/bundles/PassIT",
  publicUrl: "https://www.formip.com/pages/opportunites-it",  // page Thinkific du radar : « Partager » renvoie toujours ici
  utm: "utm_source=radar&utm_medium=page&utm_campaign=radar-opportunites-it"
};
var FONTS = "https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Inter:wght@400;500;600;700&display=swap";
var SCRIPT = document.currentScript;
var BASE = SCRIPT && SCRIPT.src ? SCRIPT.src.replace(/[^\/]*(\?.*)?$/, "") : "";

function start() {
  var box = document.getElementById("radar-it");
  if (!box) { box = document.createElement("div"); box.id = "radar-it"; if (SCRIPT && SCRIPT.parentNode) SCRIPT.parentNode.insertBefore(box, SCRIPT); else document.body.appendChild(box); }
  if (box.getAttribute("data-ready")) return;
  box.setAttribute("data-ready", "1");
  var mode = box.getAttribute("data-mode") || (/github\.io$/.test(location.hostname) || location.protocol === "file:" ? "standalone" : "site");
  if (!document.querySelector('link[href="' + FONTS + '"]')) {
    var f = document.createElement("link"); f.rel = "stylesheet"; f.href = FONTS; document.head.appendChild(f);
  }
  var host = document.createElement("formip-radar");
  if (mode === "site") {
    host.className = "site";
    var s = document.createElement("style"); s.textContent = "body:has(formip-radar.site){overflow-x:clip}"; document.head.appendChild(s);
  }
  if (box.getAttribute("data-top")) host.style.setProperty("--sticky-top", parseInt(box.getAttribute("data-top"), 10) + "px");
  box.appendChild(host);
  var root = host.attachShadow ? host.attachShadow({ mode: "open" }) : host;
  root.innerHTML = "<style>" + CSS + "</style><div class=\"loading\">Chargement du radar des opportunités IT…</div>";
  var src = box.getAttribute("data-src") || BASE + "offers.json";
  var load = window.RADAR_DATA ? Promise.resolve(window.RADAR_DATA)
    : fetch(src, { cache: "no-cache" }).then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); });
  load.then(function (data) {
    root.innerHTML = "<style>" + CSS + "</style>" + HTML;
    boot(root, data, mode);
  }).catch(function (e) {
    var l = root.querySelector(".loading");
    if (l) l.innerHTML = "Le radar n'a pas pu se charger. Rechargez la page dans un instant ou <a href=\"https://formip.github.io/radar-emploi-it/\" target=\"_blank\" rel=\"noopener\">ouvrez la version complète</a>.";
    if (window.console) console.error("Radar des opportunités IT :", e);
  });
}
if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();

function boot(ROOT, DATA, MODE) {
  /* ---------- À personnaliser ---------- */

  /* ---------- Référentiels ---------- */
  const CATS = {
    support:{n:"Support & proximité", c:"#0F87B0", reco:"CompTIA A+", d:"Helpdesk, support utilisateurs, technicien de proximité"},
    reseau:{n:"Systèmes & réseaux", c:"#D9730D", reco:"CCNA", d:"Administration systèmes, réseaux, infrastructure"},
    cyber:{n:"Cybersécurité", c:"#C2255C", reco:"CompTIA Security+", d:"SOC, sécurité des systèmes, audit, gouvernance"},
    cloud:{n:"Cloud & DevOps", c:"#7B2FBE", reco:"Azure AZ-104 ou AWS Solutions Architect", d:"Cloud, automatisation, conteneurs, plateformes"}
  };
  const DOM = {"971":"Guadeloupe","972":"Martinique","973":"Guyane","974":"La Réunion","976":"Mayotte"};
  const IDF = ["75","77","78","91","92","93","94","95"];
  const STATUS = [["todo","À postuler"],["sent","Postulé"],["follow","Relancé"],["itw","Entretien"]];
  const $ = s => ROOT.querySelector(s);
  const $$ = s => [...ROOT.querySelectorAll(s)];
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const nf = n => Number(n).toLocaleString("fr-FR");
  const ke = v => v == null ? "n. c." : (Math.round(v / 100) / 10).toLocaleString("fr-FR") + " k€";
  const pc = (a, b) => b ? Math.round(100 * a / b) + " %" : "0 %";
  const norm = s => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const plural = (n, s, p) => n > 1 ? (p || s + "s") : s;
  const icon = n => `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">${ICONS[n]}</svg>`;
  const median = v => { if (!v.length) return null; const s = [...v].sort((a, b) => a - b), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
  const quant = (v, p) => { if (!v.length) return null; const s = [...v].sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.floor(p * (s.length - 1)))]; };
  const LS = {
    get(k) { try { return JSON.parse(localStorage.getItem("radar." + k)); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem("radar." + k, JSON.stringify(v)); } catch (e) {} }
  };
  const link = k => { const u = CONFIG[k + "Url"]; return MODE === "site" ? u : u + (u.includes("?") ? "&" : "?") + CONFIG.utm; };

  /* ---------- Préparation des données ---------- */
  const NOW = new Date(), T0 = Date.UTC(NOW.getFullYear(), NOW.getMonth(), NOW.getDate());
  const TODAY = new Date(T0).toISOString().slice(0, 10);
  const ageOf = p => Math.max(0, Math.round((T0 - Date.parse(p + "T00:00:00Z")) / 864e5));
  const O = DATA.offers.filter(o => { o.a = ageOf(o.p); return o.a <= 30 && !(o.e && o.e < TODAY); });
  O.forEach(o => {
    o.m = o.lo ? (o.lo + o.hi) / 2 : null;
    o.st = !!(o.lo && o.w && o.ct !== "Alternance" && o.ct !== "Stage");
    o._s = norm([o.t, o.c, o.v, o.ct, o.ce.join(" "), o.sk.join(" "), o.rq.join(" "), (MAP[o.d] || [DOM[o.d] || ""])[0], DATA.regions[o.g] || "", CATS[o.k].n].join(" "));
  });
  const BYID = Object.fromEntries(O.map(o => [o.i, o]));
  const Q = {};
  for (const k in CATS) { const v = O.filter(o => o.k === k && o.st).map(o => o.m); Q[k] = { q1: quant(v, .25), med: median(v), q3: quant(v, .75), n: v.length }; }
  function scoreOf(o) {
    const f = o.a <= 1 ? 30 : o.a <= 3 ? 26 : o.a <= 7 ? 20 : o.a <= 14 ? 12 : o.a <= 21 ? 6 : 2;
    const s1 = o.lo ? 15 : o.tj ? 10 : 0;
    let s2 = 0;
    if (o.st && Q[o.k].n >= 8) { const q = Q[o.k]; s2 = o.m >= q.q3 ? 20 : o.m >= q.med ? 14 : o.m >= q.q1 ? 8 : 3; }
    else if (o.lo || o.tj) s2 = 8;
    const c = ({ "CDI": 15, "Fonction publique": 13, "Alternance": 12, "CDD": 9, "Freelance": 9, "Intérim": 7, "Stage": 6 })[o.ct] ?? 5;
    const n = o.sk.length, p = n >= 5 ? 10 : n >= 3 ? 7 : n >= 1 ? 4 : 0;
    const b = (o.r ? 4 : 0) + (o.ce.length ? 3 : 0) + (o.j ? 3 : 0);
    o.sp = [["Fraîcheur", f, 30], ["Salaire affiché", s1, 15], ["Niveau du salaire", s2, 20], ["Contrat", c, 15], ["Précision de l'annonce", p, 10], ["Atouts", b, 10]];
    o.sc = f + s1 + s2 + c + p + b;
  }
  O.forEach(scoreOf);
  // section premium : Suisse romande et Luxembourg, à part des chiffres et de la carte de la France
  const COUNTRY = { CH: ["Suisse romande", "en Suisse romande"], LU: ["Luxembourg", "au Luxembourg"] };
  const where = o => o.co ? COUNTRY[o.co][1] : "en France";
  const IO = (DATA.intl || []).filter(o => { o.a = ageOf(o.p); return o.a <= 30 && !(o.e && o.e < TODAY) && CATS[o.k] && COUNTRY[o.co]; });
  IO.forEach(o => { o.m = o.lo ? (o.lo + o.hi) / 2 : null; o.st = false; scoreOf(o); BYID[o.i] = o; });
  const money = (v, cur) => cur === "CHF" ? (Math.round(v / 100) / 10).toLocaleString("fr-FR") + " k CHF" : ke(v);
  const band = s => s >= 80 ? ["Pépite", "#1B8A5A"] : s >= 65 ? ["Solide", "#0F87B0"] : s >= 45 ? ["À étudier", "#5C6B7A"] : ["À vérifier", "#A3AEBA"];

  /* ---------- État ---------- */
  const st = { k: "", zone: "", ct: "", jr: false, sal: false, nw: false, rm: false, nv: false, cert: "", q: "", sort: "score", shown: 20, tab: "all" };
  let SEL = LS.get("sel") || {};
  let PREV = null;
  (function visits() {
    const last = LS.get("last");
    if (last && last < TODAY) { PREV = last; LS.set("prev", last); } else PREV = LS.get("prev");
    LS.set("last", TODAY);
  })();
  (function restore() {
    const m = /^#(tous|support|reseau|cyber|cloud)-(fr|d[0-9ab]{2,3}|r[a-z]{3})$/i.exec(location.hash || "");
    if (m) {
      st.k = m[1] === "tous" ? "" : m[1].toLowerCase();
      const z = m[2].toUpperCase();
      st.zone = z === "FR" ? "" : z[0] === "D" ? "D:" + z.slice(1) : "R:" + z.slice(1);
    } else {
      const p = LS.get("prefs");
      if (p) { st.k = CATS[p.k] ? p.k : ""; st.zone = typeof p.zone === "string" ? p.zone : ""; st.jr = !!p.jr; }
    }
    if (st.zone) { const [t, c] = st.zone.split(":"); if (t === "D" ? !(MAP[c] || DOM[c]) : !DATA.regions[c]) st.zone = ""; }
  })();
  function zoneName(z = st.zone) { if (!z) return "France entière"; const [t, c] = z.split(":"); return t === "D" ? (MAP[c] ? MAP[c][0] : DOM[c] || c) : DATA.regions[c]; }
  function pass(o, opt = {}) {
    if (!opt.noK && st.k && o.k !== st.k) return false;
    if (!opt.noZone && st.zone) { const [t, c] = st.zone.split(":"); if (t === "D" ? o.d !== c : o.g !== c) return false; }
    if (st.ct && o.ct !== st.ct) return false;
    if (st.jr && !o.j) return false;
    if (st.sal && !o.lo && !o.tj) return false;
    if (st.nw && o.a > 7) return false;
    if (st.rm && !o.r) return false;
    if (st.nv && !(PREV && o.p > PREV)) return false;
    if (st.cert && !o.ce.includes(st.cert)) return false;
    if (WORDS.length && !WORDS.every(w => o._s.includes(w))) return false;
    return true;
  }
  let WORDS = [], LIST = [];

  /* ---------- Carte ---------- */
  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  function ramp(color) {
    const stops = [[240, 243, 245], hex(color).map(v => Math.round(v + (255 - v) * .55)), hex(color), hex(color).map(v => Math.round(v * .45))];
    return t => { const x = Math.max(0, Math.min(1, t)) * 3, i = Math.min(2, Math.floor(x)), f = x - i; return "rgb(" + stops[i].map((v, j) => Math.round(v + (stops[i + 1][j] - v) * f)).join(",") + ")"; };
  }
  (function buildMap() {
    const path = c => `<path class="dep" data-d="${c}" d="${MAP[c][1]}"/>`;
    $("#map").innerHTML = Object.keys(MAP).map(path).join("");
    const nums = IDF.flatMap(c => MAP[c][1].match(/-?\d+(\.\d+)?/g).map(Number));
    const xs = nums.filter((_, i) => i % 2 === 0), ys = nums.filter((_, i) => i % 2 === 1);
    const x0 = Math.min(...xs) - 1, y0 = Math.min(...ys) - 1;
    $("#idf").setAttribute("viewBox", [x0, y0, Math.max(...xs) - x0 + 1, Math.max(...ys) - y0 + 1].join(" "));
    $("#idf").innerHTML = IDF.map(path).join("");
    const box = $("#mapbox"), tip = $("#tip");
    box.addEventListener("mousemove", e => {
      const p = e.target.closest(".dep"); if (!p) { tip.style.display = "none"; return; }
      const c = p.dataset.d, l = O.filter(o => o.d === c && pass(o, { noZone: true })), m = median(l.filter(o => o.st).map(o => o.m));
      tip.innerHTML = `<b>${esc(MAP[c][0])} (${c})</b><br>${nf(l.length)} ${plural(l.length, "opportunité")}${m ? `<br>Salaire médian affiché : ${ke(m)}` : ""}`;
      tip.style.display = "block"; tip.style.left = Math.min(e.clientX + 14, innerWidth - 260) + "px"; tip.style.top = (e.clientY + 14) + "px";
    });
    box.addEventListener("mouseleave", () => tip.style.display = "none");
    box.addEventListener("click", e => { const p = e.target.closest(".dep"); if (!p) return; setZone(st.zone === "D:" + p.dataset.d ? "" : "D:" + p.dataset.d); });
  })();
  function renderMap() {
    const cnt = {}, reg = {};
    O.forEach(o => { if (pass(o, { noZone: true })) { if (o.d) cnt[o.d] = (cnt[o.d] || 0) + 1; if (o.g) reg[o.g] = (reg[o.g] || 0) + 1; } });
    const max = Math.max(1, ...Object.keys(MAP).map(c => cnt[c] || 0));
    const color = ramp(st.k ? CATS[st.k].c : "#33506B");
    const [zt, zc] = st.zone.split(":");
    $$(".dep").forEach(p => {
      const c = p.dataset.d, v = cnt[c] || 0;
      p.style.fill = v ? color(.12 + .88 * Math.sqrt(v / max)) : "#ECEEF0";
      const on = zt === "D" && zc === c; p.classList.toggle("sel", on); if (on) p.parentNode.appendChild(p);
      p.classList.toggle("insel", zt === "R" && DATA.dep2reg[c] === zc);
    });
    $("#lg-ramp").style.background = `linear-gradient(90deg,${[0, .25, .5, .75, 1].map(t => color(.12 + .88 * t)).join(",")})`;
    $("#lg-max").textContent = nf(max);
    $("#dom").innerHTML = Object.entries(DOM).filter(([c]) => cnt[c]).map(([c, n]) => `<button class="chip" type="button" data-zone="D:${c}" aria-pressed="${st.zone === "D:" + c}">${n} <small>${cnt[c]}</small></button>`).join("");
    // listes déroulantes de zone (héros + carte), avec les compteurs de la sélection en cours
    const total = O.filter(o => pass(o, { noZone: true })).length;
    let h = `<option value="">France entière (${nf(total)})</option>`;
    for (const [rc, rn] of Object.entries(DATA.regions).sort((a, b) => a[1].localeCompare(b[1], "fr"))) {
      if (!reg[rc]) continue;
      h += `<optgroup label="${esc(rn)}"><option value="R:${rc}">Toute la région ${esc(rn)} (${nf(reg[rc])})</option>`;
      Object.keys(DATA.dep2reg).filter(d => DATA.dep2reg[d] === rc && cnt[d]).sort().forEach(d => { h += `<option value="D:${d}">${d} · ${esc(MAP[d] ? MAP[d][0] : DOM[d])} (${nf(cnt[d])})</option>`; });
      h += "</optgroup>";
    }
    for (const id of ["#zone", "#x-zone"]) {
      const s = $(id); s.innerHTML = h;
      if (st.zone && !s.querySelector(`option[value="${st.zone}"]`)) s.insertAdjacentHTML("beforeend", `<option value="${st.zone}">${esc(zoneName())} (0)</option>`);
      s.value = st.zone;
    }
  }

  /* ---------- Tuiles métiers ---------- */
  function renderTiles() {
    $("#tiles").innerHTML = Object.entries(CATS).map(([k, c]) => {
      const l = O.filter(o => o.k === k && pass(o, { noK: true })), sal = l.filter(o => o.st).map(o => o.m);
      return `<button class="tile" type="button" data-k="${k}" style="--tc:${c.c}" aria-pressed="${st.k === k}">
        <span class="t-name">${c.n}</span><span class="sub">${c.d}</span>
        <span class="num">${nf(l.length)}</span>
        <span class="t-rows"><span>Salaire médian affiché</span><b>${sal.length >= 5 ? ke(median(sal)) : "n. c."}</b>
        <span>Publiées cette semaine</span><b>${nf(l.filter(o => o.a <= 7).length)}</b>
        <span>Ouvertes aux débutants</span><b>${nf(l.filter(o => o.j).length)}</b></span>
        <span class="pick">${st.k === k ? "Sélectionnée, cliquez pour tout revoir" : "Voir cette famille"}</span></button>`;
    }).join("");
    $("#x-k").innerHTML = `<option value="">Tous les métiers IT</option>` + Object.entries(CATS).map(([k, c]) => `<option value="${k}">${c.n}</option>`).join("");
    $("#x-k").value = st.k; $("#x-jr").checked = st.jr;
  }

  /* ---------- Synthèse et marché ---------- */
  function topN(list, fn, n) { const c = {}; list.forEach(o => fn(o).forEach(x => { if (x) c[x] = (c[x] || 0) + 1; })); return Object.entries(c).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, n); }
  function rows(el, entries, attr) {
    const max = Math.max(1, ...entries.map(e => e[1]));
    $(el).innerHTML = entries.length ? entries.map(([l, v, val]) => `<button class="row" type="button" ${attr}="${esc(val ?? l)}" title="Filtrer sur ${esc(l)}"><span>${esc(l)}</span><i style="width:${Math.max(4, Math.round(v / max * 100))}%"></i><em>${nf(v)}</em></button>`).join("") : `<span class="none">Rien de significatif dans cette sélection</span>`;
  }
  function renderMarket(L) {
    const hc = st.k ? CATS[st.k].c : "#33506B";
    $("#carte").style.setProperty("--hc", hc);
    const sal = L.filter(o => o.st).map(o => o.m), n = L.length, med = median(sal), new7 = L.filter(o => o.a <= 7).length;
    const title = (st.k ? CATS[st.k].n : "Tous les métiers IT") + " · " + zoneName();
    $("#syn-title").textContent = title;
    const certs = topN(L, o => o.ce, 6), skills = topN(L, o => o.sk, 8), jr = L.filter(o => o.j).length;
    const mk = s => `<span class="mark">${s}</span>`;
    let t = "";
    if (!n) t = "Aucune opportunité ne correspond à cette sélection cette semaine. Élargissez la zone ou retirez un filtre : le marché bouge chaque lundi.";
    else {
      t = `${mk(nf(n) + " " + plural(n, "opportunité"))} ${n > 1 ? "correspondent" : "correspond"} à votre recherche, dont ${mk(nf(new7))} ${plural(new7, "publiée")} ces 7 derniers jours. `;
      t += sal.length >= 5 ? `Le salaire médian affiché est de ${mk(ke(med))} brut par an, et la moitié des annonces se situent entre ${ke(quant(sal, .25))} et ${ke(quant(sal, .75))}. ` : `Trop peu d'annonces affichent leur salaire ici pour donner une médiane fiable. `;
      t += certs.length ? `Certification la plus citée : ${mk(esc(certs[0][0]))} (${certs[0][1]} ${plural(certs[0][1], "annonce")}). ` : `Aucune certification n'est exigée noir sur blanc : c'est là qu'en avoir une vous distingue. `;
      if (skills.length >= 3) t += `À mettre en avant dans votre CV : <b>${skills.slice(0, 3).map(s => esc(s[0])).join(", ")}</b>. `;
      if (jr && !st.jr) t += `${mk(nf(jr))} ${jr > 1 ? "sont ouvertes" : "est ouverte"} aux débutants.`;
    }
    $("#syn-text").innerHTML = t;
    $("#syn-nums").innerHTML = `<div class="syn-num"><span class="num">${nf(n)}</span><span>${plural(n, "opportunité")} dans votre sélection</span></div>
      <div class="syn-num"><span class="num">${sal.length >= 5 ? ke(med) : "n. c."}</span><span>salaire médian affiché, sur ${nf(sal.length)} ${plural(sal.length, "annonce")}</span></div>
      <div class="syn-num"><span class="num">${nf(L.filter(o => o.sc >= 80).length)}</span><span>${plural(L.filter(o => o.sc >= 80).length, "pépite")} : indice de 80 ou plus</span></div>`;
    $("#syn-go").innerHTML = `Voir ${n > 1 ? "ces " + nf(n) + " opportunités" : "cette sélection"}${icon("down")}`;
    $("#where").textContent = "· " + zoneName();
    $("#where-cap").textContent = `${nf(n)} ${plural(n, "annonce")} ${st.k ? "en " + CATS[st.k].n.toLowerCase() : "tous métiers confondus"}. Cliquez sur une ligne pour filtrer la liste.`;
    $("#facts").innerHTML = [[pc(L.filter(o => o.lo || o.tj).length, n), "affichent un salaire"], [pc(L.filter(o => o.r).length, n), "télétravail possible"], [pc(L.filter(o => o.rq.includes("Anglais")).length, n), "demandent l'anglais"], [pc(L.filter(o => o.ce.length).length, n), "citent une certification"], [pc(jr, n), "débutant accepté"]]
      .map(([v, l]) => `<div class="fact"><span class="num">${v}</span><span>${l}</span></div>`).join("");
    // histogramme des salaires : tranches de 5 k€ de 20 à 80 k€ et plus
    if (sal.length >= 8) {
      const bins = Array(13).fill(0); sal.forEach(v => bins[Math.max(0, Math.min(12, Math.floor((v - 20000) / 5000)))]++);
      const mx = Math.max(...bins), top = bins.indexOf(mx), pos = Math.max(0, Math.min(100, (med - 20000) / 65000 * 100));
      $("#histo-box").innerHTML = `<div class="histo">${bins.map((b, i) => `<div class="slot"><div class="bar" style="height:${b ? Math.max(3, b / mx * 82) : 0}%" data-tip="${i === 12 ? "80 k€ et plus" : (20 + i * 5) + " à " + (25 + i * 5) + " k€"} : ${b} ${plural(b, "annonce")}">${i === top ? `<b>${b}</b>` : ""}</div></div>`).join("")}
        <div class="median${pos > 60 ? " flip" : ""}" style="left:${pos}%"><span>médiane ${ke(med)}</span></div></div>
        <div class="axis"><span style="left:0">20 k€</span><span style="left:${3 / 13 * 100}%">35 k€</span><span style="left:${6 / 13 * 100}%">50 k€</span><span style="left:${9 / 13 * 100}%">65 k€</span><span style="left:100%">80 k€ et plus</span></div>`;
    } else $("#histo-box").innerHTML = `<span class="none">Moins de 8 annonces affichent un salaire exploitable dans cette sélection : pas de répartition fiable.</span>`;
    rows("#l-cert", certs, "data-cert");
    $("#reco").textContent = st.k ? `Notre conseil sur ce métier : ${CATS[st.k].reco}, la certification qui distingue le plus un dossier.` : "";
    rows("#l-sk", skills.slice(0, 6), "data-q");
    rows("#l-co", topN(L, o => [o.c === "Entreprise confidentielle" ? "" : o.c], 6), "data-q");
    const isDep = st.zone.startsWith("D:");
    $("#l-pl-t").textContent = isDep ? "Villes en tête" : "Départements en tête";
    if (isDep) rows("#l-pl", topN(L, o => [o.v], 6), "data-q");
    else rows("#l-pl", topN(L, o => [o.d], 6).map(([d, v]) => [(MAP[d] ? MAP[d][0] : DOM[d] || d) + " (" + d + ")", v, "D:" + d]), "data-zone");
  }

  /* ---------- Conseils et prompts ---------- */
  function advice(o) {
    const a = [], q = Q[o.k];
    if (o.co === "CH") a.push("Poste en Suisse : si vous habitez en France, c'est l'employeur qui demande pour vous le permis G de frontalier. Comparez le salaire en net, après assurance maladie et coût de la vie.");
    if (o.co === "LU") a.push("Poste au Luxembourg : vous pouvez l'occuper en restant résident français, comme frontalier. Vérifiez l'imposition et le nombre de jours de télétravail autorisés avant de signer.");
    if (o.rq.includes("Permis de travail suisse exigé")) a.push("L'annonce parle de nationalité suisse ou de permis de travail : demandez au recruteur si un futur frontalier peut postuler avant de préparer votre dossier.");
    if (o.rq.includes("Allemand")) a.push("L'allemand est demandé : indiquez votre niveau réel (A2, B1, B2…), le recruteur le vérifiera en entretien.");
    if (o.a <= 2) a.push("Annonce toute fraîche : postulez aujourd'hui, les premières candidatures sont lues en premier.");
    else if (o.a >= 21) a.push(`Annonce publiée il y a ${o.a} jours : écrivez ou appelez le recruteur pour vérifier que le poste est toujours ouvert avant de préparer votre dossier.`);
    if (o.ce.length) a.push(`L'annonce cite ${o.ce.join(", ")}. Si vous l'avez, placez-la tout en haut du CV. Si vous la préparez, écrivez « en cours de préparation » avec la date d'examen prévue.`);
    else a.push(`Aucune certification n'est exigée. Sur ce métier, ${CATS[o.k].reco} est celle qui distingue le plus un dossier.`);
    if (o.sk.length) a.push(`Reprenez ces mots-clés tels quels dans votre CV, s'ils correspondent à votre expérience (projets, labs et stages compris) : ${o.sk.slice(0, 6).join(", ")}.`);
    if (o.st && q.med) a.push(o.m >= q.med ? `Le salaire affiché se situe au niveau ou au-dessus de la médiane du métier (${ke(q.med)}) : attendez-vous à plus de candidats, soignez l'accroche.` : `Le salaire affiché est sous la médiane du métier (${ke(q.med)}) : un point à négocier si votre profil dépasse les attentes.`);
    if (!o.lo && !o.tj) a.push("Le salaire n'est pas affiché : demandez la fourchette dès le premier échange, c'est une question normale.");
    if (o.x >= 2 && !o.j) a.push(`L'annonce demande environ ${o.x} ans d'expérience. Si vous en avez un peu moins, postulez quand même en montrant des réalisations concrètes : ce chiffre est souvent indicatif.`);
    if (o.j && o.ct !== "Alternance" && o.ct !== "Stage") a.push("Poste ouvert aux débutants : mettez en avant vos labs, vos projets personnels et vos certifications plutôt que vos années d'expérience.");
    if (o.rq.includes("Anglais")) a.push("L'anglais est demandé : indiquez votre niveau précis (B2, C1) et préparez deux phrases de présentation en anglais pour l'entretien.");
    if (o.rq.includes("Habilitation défense")) a.push("Une habilitation de sécurité est mentionnée : la procédure prend plusieurs semaines et suppose en général la nationalité française ou européenne.");
    if (o.rq.includes("Permis B")) a.push("Le permis B est demandé, souvent pour des déplacements chez les utilisateurs : mentionnez-le en tête de CV.");
    if (o.rq.includes("Astreintes")) a.push("Le poste comporte des astreintes : demandez leur fréquence et leur rémunération pendant l'entretien.");
    if (o.ct === "Intérim") a.push("Annonce d'agence d'intérim : un appel à l'agence le jour même fait souvent la différence, et beaucoup de missions débouchent sur un CDI.");
    if (o.ct === "Alternance") a.push("Alternance : vérifiez le diplôme visé et le rythme. Si vous n'avez pas encore d'école, dites-le, l'entreprise peut vous orienter.");
    if (o.r) a.push("Le télétravail est évoqué : précisez que vous êtes autonome à distance (outil de tickets, prise en main à distance, visio).");
    if (o.via) a.push("Annonce relayée par Talents Handicap, forum de recrutement inclusif : la candidature passe par leur plateforme.");
    return a.slice(0, 6);
  }
  const ctx = o => `Poste : ${o.t}\nEntreprise : ${o.c}${o.v ? " (" + o.v + ")" : ""}\nContrat : ${o.ct || "non précisé"}\nMots-clés relevés dans l'annonce : ${[...o.ce, ...o.sk, ...o.rq].join(", ") || "aucun"}\nLien de l'annonce : ${o.u}${o.co ? "\nPays : " + COUNTRY[o.co][0] + " (je postule depuis la France)" : ""}`;
  const PROMPTS = {
    cv: ["CV", o => `Tu es un recruteur IT expérimenté ${where(o)}. Aide-moi à adapter mon CV à cette annonce.\n\n${ctx(o)}\n\nTexte complet de l'annonce :\n[COLLEZ ICI LE TEXTE DE L'ANNONCE]\n\nMon CV actuel :\n[COLLEZ ICI VOTRE CV]\n\nCe que j'attends :\n1. Les 5 écarts les plus importants entre mon CV et l'annonce.\n2. Un titre de CV et un résumé de 3 lignes adaptés à ce poste.\n3. Mes expériences réécrites avec des verbes d'action et des résultats chiffrés, en reprenant les mots-clés de l'annonce uniquement quand ils correspondent à ce que j'ai vraiment fait.\n4. La rubrique compétences et certifications réordonnée pour ce poste.\nN'invente aucune expérience ni aucune certification.${o.co ? `\n5. Le poste est ${where(o)} : adapte le CV aux usages locaux (langues avec niveau, permis de travail ou statut de frontalier, disponibilité) et signale-moi ce qui diffère d'un CV français.` : ""}`],
    lettre: ["Lettre", o => `Tu es un recruteur IT ${where(o)}. Rédige une lettre de motivation courte (moins de 200 mots), directe, sans formule creuse, pour cette annonce.\n\n${ctx(o)}\n\nTexte de l'annonce :\n[COLLEZ ICI LE TEXTE DE L'ANNONCE]\n\nMon profil (CV ou quelques lignes) :\n[COLLEZ ICI VOTRE CV]\n\nStructure : 1) pourquoi cette entreprise et ce poste précisément, 2) deux réalisations concrètes qui prouvent que je peux tenir le poste, 3) une proposition d'échange. Ton professionnel, vouvoiement. N'invente rien sur mon parcours.`],
    message: ["Message au recruteur", o => `Rédige un message de 4 lignes maximum à envoyer au recruteur (LinkedIn ou e-mail) après ma candidature à cette annonce.\n\n${ctx(o)}\n\nMon atout principal pour ce poste : [EN UNE PHRASE]\n\nLe message doit : dire que j'ai postulé, donner mon atout en une phrase concrète, proposer un échange de 15 minutes. Vouvoiement, aucun superlatif. Donne deux variantes.`],
    entretien: ["Entretien", o => `Tu es responsable technique et tu recrutes pour ce poste. Prépare-moi à l'entretien.\n\n${ctx(o)}\n\nMon profil :\n[COLLEZ ICI VOTRE CV]\n\n1. Pose-moi les 10 questions techniques les plus probables d'après les mots-clés de l'annonce, de la plus simple à la plus difficile.\n2. Ajoute 5 questions de comportement (motivation, gestion d'un incident, travail en équipe).\n3. Pour chaque question, donne les points attendus dans une bonne réponse.\n4. Termine par 3 questions pertinentes que je peux poser au recruteur.\nEnsuite, propose-moi de simuler l'entretien question par question.`],
    relance: ["Relance", o => `Rédige un message de relance court (5 lignes maximum), poli et confiant, pour une candidature restée sans réponse.\n\n${ctx(o)}\nCandidature envoyée le : [DATE]\nMon atout principal : [EN UNE PHRASE]\n\nRappelle le poste, redis mon atout en une phrase, propose un échange de 15 minutes. Donne une version e-mail et une version LinkedIn. Vouvoiement.`]
  };
  const GENERAL = {
    plan: ["Mon plan de recherche sur 4 semaines", `Tu es un coach emploi spécialisé dans les métiers de l'informatique en France.\nJe cherche un poste de [MÉTIER VISÉ] autour de [VILLE] (rayon de [X] km), en [CDI / alternance / intérim].\nMon profil : [COLLEZ VOTRE CV OU RÉSUMEZ VOTRE PARCOURS]\n\nConstruis un plan de recherche sur 4 semaines : nombre de candidatures par semaine, types d'entreprises à viser (ESN, intégrateurs, collectivités, PME, agences d'intérim spécialisées IT), mots-clés de recherche, certifications ou labs à mettre en avant, et une routine quotidienne de 30 minutes. Sois concret et réaliste.`],
    cv: ["Le diagnostic de mon CV", `Tu es un recruteur IT expérimenté en France. Voici mon CV :\n[COLLEZ VOTRE CV]\n\nJe vise des postes de [MÉTIER VISÉ]. Analyse mon CV comme le ferait un logiciel de tri, puis comme un recruteur :\n1. ce qui bloque,\n2. ce qui manque (mots-clés, certifications, résultats chiffrés),\n3. une version réécrite du titre, du résumé et des expériences.\nN'invente aucune expérience.`],
    relance: ["Ma relance après une semaine", `Rédige un message de relance court (5 lignes maximum), poli et confiant, pour une candidature envoyée il y a [X] jours au poste de [INTITULÉ] chez [ENTREPRISE].\nRappelle en une phrase ce que j'apporte : [VOTRE ATOUT PRINCIPAL].\nPropose un échange de 15 minutes. Donne une version e-mail et une version LinkedIn. Vouvoiement.`]
  };

  /* ---------- Fenêtre « préparer ma candidature » ---------- */
  const dlg = $("#dlg");
  function toast(m) { const t = $("#toast"); t.textContent = m; t.style.display = "block"; clearTimeout(toast.t); toast.t = setTimeout(() => t.style.display = "none", 3200); }
  function copyText(txt, okMsg, ta) {
    const done = () => toast(okMsg);
    const manual = () => {
      let el = ta, tmp = false;
      if (!el) { el = document.createElement("textarea"); el.value = txt; el.style.cssText = "position:fixed;top:0;left:0;opacity:0"; (dlg.open ? dlg : document.body).appendChild(el); tmp = true; }
      el.focus(); el.select(); let ok = false; try { ok = document.execCommand("copy"); } catch (e) {}
      if (tmp) el.remove();
      ok ? done() : toast(ta ? "Le texte est sélectionné : faites Ctrl+C (ou Cmd+C) pour le copier." : "Copie impossible dans ce navigateur.");
    };
    try { navigator.clipboard.writeText(txt).then(done, manual); } catch (e) { manual(); }
  }
  const copyFrom = ta => copyText(ta.value, "Copié. Collez-le dans votre IA, puis ajoutez l'annonce et votre CV.", ta);
  function promptBox(key, text, tabs) {
    return `${tabs ? `<div class="ptabs">${Object.entries(PROMPTS).map(([k, [l]]) => `<button class="btn sm" type="button" data-ptab="${k}" aria-pressed="${k === key}">${l}</button>`).join("")}</div>` : ""}
      <textarea id="ptext" readonly aria-label="Prompt à copier">${esc(text)}</textarea>
      <div class="dlg-foot"><button class="btn primary" type="button" id="pcopy">${icon("copy")}Copier ce prompt</button><span class="hint">Remplacez les passages entre crochets avant d'envoyer.</span></div>`;
  }
  function openOffer(id, tab = "cv") {
    const o = BYID[id]; if (!o) return;
    const [bl] = band(o.sc);
    $("#dlg-in").innerHTML = `<div class="dlg-head"><div style="flex:1"><h2 id="dlg-t">${esc(o.t)}</h2><p>${esc(o.c)}${o.v ? " · " + esc(o.v) : ""} · ${esc(o.ct || "contrat non précisé")} · ${ago(o.a)}</p></div>
        <button class="btn sm" type="button" data-close aria-label="Fermer">${icon("x")}</button></div>
      <div class="dlg-body">
        <div><h3>Indice d'opportunité : ${o.sc} sur 100 (${bl.toLowerCase()})</h3><div class="parts">${o.sp.map(([l, v, m]) => `<div class="part"><span>${l}</span><i style="--w:${Math.round(v / m * 100)}%"></i><em>${v} / ${m}</em></div>`).join("")}</div></div>
        <div><h3>Nos conseils pour cette opportunité</h3><ul class="tips">${advice(o).map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>
        <div><h3>Vos prompts de candidature</h3><div id="pbox" data-id="${o.i}">${promptBox(tab, PROMPTS[tab][1](o), true)}</div></div>
        <div class="dlg-foot"><a class="btn accent" href="${esc(o.u)}" target="_blank" rel="noopener nofollow">Voir l'annonce et postuler${icon("ext")}</a>
          <button class="btn star" type="button" data-star="${o.i}" aria-pressed="${!!SEL[o.i]}">${icon("star")}${SEL[o.i] ? "Dans ma sélection" : "Garder dans ma sélection"}</button></div>
      </div>`;
    showDlg();
  }
  function openGeneral(key, o) {
    const [title, text] = o ? [PROMPTS[key][0] + " · " + o.t, PROMPTS[key][1](o)] : GENERAL[key];
    $("#dlg-in").innerHTML = `<div class="dlg-head"><div style="flex:1"><h2 id="dlg-t">${esc(title)}</h2><p>Un prompt prêt à coller dans ChatGPT, Claude ou Gemini.</p></div><button class="btn sm" type="button" data-close aria-label="Fermer">${icon("x")}</button></div>
      <div class="dlg-body"><div id="pbox">${promptBox(key, text, false)}</div></div>`;
    showDlg();
  }
  function showDlg() { if (!dlg.open) { try { dlg.showModal(); } catch (e) { dlg.setAttribute("open", ""); } } dlg.scrollTop = 0; }
  dlg.addEventListener("click", e => {
    if (e.target === dlg || e.target.closest("[data-close]")) { dlg.close(); return; }
    const tab = e.target.closest("[data-ptab]");
    if (tab) { const box = $("#pbox"), o = BYID[box.dataset.id]; box.innerHTML = promptBox(tab.dataset.ptab, PROMPTS[tab.dataset.ptab][1](o), true); return; }
    if (e.target.closest("#pcopy")) copyFrom($("#ptext"));
    const s = e.target.closest("[data-star]"); if (s) { toggleSel(s.dataset.star); s.setAttribute("aria-pressed", !!SEL[s.dataset.star]); s.lastChild.textContent = SEL[s.dataset.star] ? "Dans ma sélection" : "Garder dans ma sélection"; }
  });

  /* ---------- Sélection personnelle ---------- */
  function saveSel() { LS.set("sel", SEL); const n = Object.keys(SEL).length; $("#sel-n").textContent = n; $("#sel-n2").textContent = n; }
  function toggleSel(id) {
    if (SEL[id]) { delete SEL[id]; toast("Retirée de votre sélection."); }
    else { const o = BYID[id]; if (!o) return; SEL[id] = { t: o.t, c: o.c, v: o.v, u: o.u, k: o.k, s: "todo", ts: TODAY }; toast("Ajoutée à votre sélection. Retrouvez-la dans l'onglet « Ma sélection »."); }
    saveSel(); renderList(false); renderPremium(false);
  }

  /* ---------- Liste ---------- */
  const ago = a => a <= 0 ? "publiée aujourd'hui" : a === 1 ? "publiée hier" : `publiée il y a ${a} jours`;
  function ringSvg(o) {
    const [l, c] = band(o.sc), r = 23, C = 2 * Math.PI * r;
    return `<button class="ring" type="button" data-open="${o.i}" title="Indice d'opportunité ${o.sc} sur 100 : voir le détail" aria-label="Indice d'opportunité ${o.sc} sur 100, ${l}. Voir le détail">
      <svg viewBox="0 0 54 54"><circle cx="27" cy="27" r="${r}" fill="none" stroke="#ECEEF0" stroke-width="5"/><circle cx="27" cy="27" r="${r}" fill="none" stroke="${c}" stroke-width="5" stroke-linecap="round" stroke-dasharray="${(o.sc / 100 * C).toFixed(1)} ${C.toFixed(1)}"/></svg><b>${o.sc}</b><small>${l}</small></button>`;
  }
  function card(o, others = []) {
    const q = Q[o.k];
    const sal = o.lo ? `<span class="num">${money(o.lo, o.cur)}${o.hi !== o.lo ? " à " + money(o.hi, o.cur) : ""}</span><small>brut annuel</small>${o.st && q.med && o.m >= q.med * 1.08 ? `<br><span class="vs">au-dessus de la médiane du métier</span>` : ""}`
      : o.tj ? `<span class="num">${nf(o.tj)} €</span><small>par jour (freelance)</small>` : `<small>Salaire non affiché</small>`;
    const xp = o.j ? `<span class="b jr">${icon("cap")}Débutant accepté</span>` : o.x >= 2 ? `<span class="b">${o.x} ans d'expérience${o.x >= 5 ? " et plus" : ""}</span>` : o.sr ? `<span class="b">Profil confirmé</span>` : "";
    return `<article class="card" style="--tc:${CATS[o.k].c}" id="o-${o.i}">
      ${ringSvg(o)}
      <div><h3>${esc(o.t)}</h3><p class="meta">${esc(o.c)}${o.v ? " · " + esc(o.v) : ""}${o.d ? " (" + o.d + ")" : ""}${o.z && o.z !== o.v ? " (" + esc(o.z) + ")" : ""} · ${ago(o.a)}${o.via ? " · via Talents Handicap" : ""}</p></div>
      <div class="sal">${sal}</div>
      <div class="badges">${o.co ? `<span class="b co">${COUNTRY[o.co][0]}</span>` : ""}${o.a <= 3 ? `<span class="b new">Nouveau</span>` : ""}${PREV && o.p > PREV && o.a > 3 ? `<span class="b new">Depuis votre visite</span>` : ""}<span class="b cat">${CATS[o.k].n}</span><span class="b">${esc(o.ct || "Contrat non précisé")}</span>${o.wl ? `<span class="b">Taux ${esc(o.wl)}</span>` : ""}${xp}${o.r ? `<span class="b">${icon("home")}Télétravail possible</span>` : ""}${o.ce.map(c => `<span class="b cert" title="Citée dans l'annonce">${icon("check")}${esc(c)}</span>`).join("")}${o.rq.map(r => `<span class="b rq">${icon("alert")}${esc(r)}</span>`).join("")}</div>
      ${o.sk.length ? `<p class="skills">Compétences citées : ${o.sk.slice(0, 7).map(esc).join(" · ")}</p>` : ""}
      ${others.length ? `<p class="also">Aussi proposé à : ${others.slice(0, 5).map(x => `<a href="${esc(x.u)}" target="_blank" rel="noopener nofollow">${esc(x.v || (MAP[x.d] ? MAP[x.d][0] : x.d) || "autre ville")}</a>`).join(", ")}${others.length > 5 ? ` et ${others.length - 5} autres villes` : ""}</p>` : ""}
      <div class="acts"><a class="btn sm primary" href="${esc(o.u)}" target="_blank" rel="noopener nofollow">Voir l'annonce et postuler${icon("ext")}</a>
        <button class="btn sm" type="button" data-open="${o.i}">${icon("pen")}Préparer ma candidature</button>
        <button class="btn sm star" type="button" data-star="${o.i}" aria-pressed="${!!SEL[o.i]}" aria-label="${SEL[o.i] ? "Retirer de ma sélection" : "Garder dans ma sélection"}">${icon("star")}${SEL[o.i] ? "Gardée" : "Garder"}</button>
        <span class="src">Source : ${o.s}</span></div></article>`;
  }
  function selCard(id, e) {
    const o = BYID[id], days = Math.round((T0 - Date.parse(e.ts + "T00:00:00Z")) / 864e5);
    return `<article class="card" style="--tc:${CATS[e.k] ? CATS[e.k].c : "#5C6B7A"}">
      ${o ? ringSvg(o) : `<div></div>`}
      <div><h3>${esc(e.t)}</h3><p class="meta">${esc(e.c)}${e.v ? " · " + esc(e.v) : ""}${o ? " · " + ago(o.a) : " · annonce sortie du radar (plus de 30 jours ou retirée)"}</p></div>
      <div class="sal"><small>${(STATUS.find(s => s[0] === e.s) || STATUS[0])[1]} depuis ${days <= 0 ? "aujourd'hui" : days + " " + plural(days, "jour")}</small></div>
      <div class="badges">${e.s === "sent" && days >= 7 ? `<span class="remind">Relance conseillée : ${days} jours sans nouvelle</span>` : ""}</div>
      <div class="acts"><div class="status" role="group" aria-label="Statut de la candidature">${STATUS.map(([k, l]) => `<button type="button" data-status="${k}" data-id="${id}" aria-pressed="${e.s === k}">${l}</button>`).join("")}</div>
        <a class="btn sm" href="${esc(e.u)}" target="_blank" rel="noopener nofollow">Voir l'annonce${icon("ext")}</a>
        ${o ? `<button class="btn sm" type="button" data-open="${id}" data-tab="${e.s === "sent" ? "relance" : e.s === "itw" ? "entretien" : "cv"}">${icon("pen")}${e.s === "sent" ? "Prompt de relance" : e.s === "itw" ? "Préparer l'entretien" : "Préparer ma candidature"}</button>` : ""}
        <button class="btn sm" type="button" data-star="${id}">Retirer</button></div></article>`;
  }
  function renderList(resetShown = true) {
    if (resetShown) st.shown = 20;
    const isSel = st.tab === "sel";
    $("#tab-all").setAttribute("aria-selected", !isSel); $("#tab-sel").setAttribute("aria-selected", isSel);
    $("#tb2").style.display = isSel ? "none" : ""; ["#sort", "#f-ct", "#f-q"].forEach(s => $(s).style.display = isSel ? "none" : "");
    if (isSel) {
      const ids = Object.keys(SEL).sort((a, b) => (SEL[b].ts > SEL[a].ts ? 1 : -1));
      $("#count").innerHTML = `${ids.length} ${plural(ids.length, "opportunité")} dans votre sélection <small>· enregistrée dans ce navigateur</small>`;
      $("#cards").innerHTML = ids.length ? ids.map(id => selCard(id, SEL[id])).join("") + `<div class="acts" style="margin-top:6px"><button class="btn sm" type="button" id="copy-sel">${icon("copy")}Copier ma liste</button></div>`
        : `<div class="empty">Votre sélection est vide. Cliquez sur « Garder » sur une opportunité : vous suivrez ici vos candidatures, de « à postuler » à « entretien », avec un rappel de relance après 7 jours.</div>`;
      $("#more").style.display = "none"; return;
    }
    const L = [...LIST];
    if (st.sort === "score") L.sort((a, b) => b.sc - a.sc || a.a - b.a);
    else if (st.sort === "date") L.sort((a, b) => a.a - b.a || b.sc - a.sc);
    else L.sort((a, b) => (b.m || 0) - (a.m || 0) || (b.tj || 0) - (a.tj || 0) || b.sc - a.sc);
    // une même annonce publiée dans plusieurs villes n'occupe qu'une carte
    const G = [], at = {};
    for (const o of L) { const k = o.gk || (o.gk = norm(o.t).replace(/[^a-z0-9]+/g, " ").trim().slice(0, 60) + "|" + norm(o.c).slice(0, 30)); if (k in at) G[at[k]].push(o); else { at[k] = G.length; G.push([o]); } }
    const pep = L.filter(o => o.sc >= 80).length;
    $("#count").innerHTML = `${nf(L.length)} ${plural(L.length, "opportunité")} <small>· ${st.k ? CATS[st.k].n : "tous métiers"} · ${zoneName()}${pep ? " · dont " + nf(pep) + " " + plural(pep, "pépite") : ""}${G.length < L.length ? " · regroupées en " + nf(G.length) + " annonces (même poste dans plusieurs villes)" : ""}</small>`;
    let h = G.slice(0, st.shown).map(g => card(g[0], g.slice(1)));
    if (h.length >= 6) h.splice(6, 0, `<div class="nl-card"><div><h3>Recevez les nouvelles opportunités chaque lundi</h3><p>Le Signal IT, la lettre hebdomadaire de Formip : les chiffres du radar, les pépites de la semaine et un conseil pour postuler.</p></div><a class="btn accent" data-link="newsletter" href="${link("newsletter")}" target="_blank" rel="noopener">${icon("mail")}Je m'inscris</a></div>`);
    $("#cards").innerHTML = L.length ? h.join("") : `<div class="empty">Aucune opportunité ne correspond à ces filtres. Retirez un filtre ou élargissez la zone : il y en a ${nf(O.length)} sur le radar.</div>`;
    $("#more").style.display = G.length > st.shown ? "flex" : "none";
    $("#more").textContent = `Afficher 20 de plus (${nf(G.length - st.shown)} restantes)`;
  }
  /* ---------- Section premium ---------- */
  const pst = { co: "", k: "", shown: 6 };
  function renderPremium(reset = true) {
    if (!IO.length) return;
    $("#premium").hidden = false; $("#x-prem").hidden = false;
    if (reset) pst.shown = 6;
    const n = c => IO.filter(o => !c || o.co === c).length;
    $("#prem-tabs").innerHTML = [["", "Les deux"], ["CH", "Suisse romande"], ["LU", "Luxembourg"]].map(([c, l]) => `<button role="tab" type="button" data-pco="${c}" aria-selected="${pst.co === c}">${l} (${n(c)})</button>`).join("");
    const base = IO.filter(o => !pst.co || o.co === pst.co);
    $("#prem-k").innerHTML = Object.entries(CATS).map(([k, c]) => { const m = base.filter(o => o.k === k).length; return m ? `<button class="chip" type="button" data-pk="${k}" aria-pressed="${pst.k === k}">${c.n} <small>${m}</small></button>` : ""; }).join("");
    const L = base.filter(o => !pst.k || o.k === pst.k).sort((a, b) => b.sc - a.sc || a.a - b.a);
    const sal = L.filter(o => o.lo).length, nw = L.filter(o => o.a <= 7).length;
    $("#prem-count").innerHTML = `${nf(L.length)} ${plural(L.length, "opportunité")} <small>· ${pst.co ? COUNTRY[pst.co][0] : "Suisse romande et Luxembourg"} · ${nf(nw)} ${plural(nw, "publiée")} ces 7 derniers jours · ${nf(sal)} avec salaire affiché</small>`;
    $("#prem-cards").innerHTML = L.length ? L.slice(0, pst.shown).map(o => card(o)).join("") : `<div class="empty">Aucune opportunité pour ce choix cette semaine.</div>`;
    $("#prem-more").style.display = L.length > pst.shown ? "flex" : "none";
    $("#prem-more").textContent = `Afficher 10 de plus (${nf(L.length - pst.shown)} restantes)`;
  }
  function renderPills() {
    const p = [];
    if (st.k) p.push(["k", CATS[st.k].n]); if (st.zone) p.push(["zone", zoneName()]); if (st.cert) p.push(["cert", "Certification : " + st.cert]); if (st.q) p.push(["q", "« " + st.q + " »"]);
    $("#pills").innerHTML = p.map(([k, l]) => `<button class="pill" type="button" data-clear="${k}" aria-label="Retirer le filtre ${esc(l)}">${esc(l)}${icon("x")}</button>`).join("");
    const any = p.length || st.ct || st.jr || st.sal || st.nw || st.rm || st.nv;
    $("#reset").hidden = !any;
    [["#f-jr", "jr"], ["#f-sal", "sal"], ["#f-new", "nw"], ["#f-rm", "rm"], ["#f-nv", "nv"]].forEach(([s, k]) => $(s).setAttribute("aria-pressed", st[k]));
    $("#f-ct").value = st.ct; if ($("#f-q").value !== st.q) $("#f-q").value = st.q; $("#sort").value = st.sort;
  }
  function refresh() {
    WORDS = norm(st.q).split(/\s+/).filter(Boolean);
    LIST = O.filter(o => pass(o));
    renderTiles(); renderMap(); renderMarket(LIST); renderPills(); renderList();
    LS.set("prefs", { k: st.k, zone: st.zone, jr: st.jr });
    try { history.replaceState(null, "", (st.k || st.zone) ? "#" + (st.k || "tous") + "-" + (st.zone ? st.zone.replace(":", "").toLowerCase() : "fr") : location.pathname + location.search); } catch (e) {}
  }
  function setZone(z) { st.zone = z; refresh(); }
  const goList = () => $("#liste").scrollIntoView({ behavior: "smooth", block: "start" });

  /* ---------- En-tête, liens, événements ---------- */
  (function init() {
    $("#upd").textContent = new Date(DATA.generated + "T00:00:00Z").toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
    $("#k-total").textContent = nf(O.length);
    const n7 = O.filter(o => o.a <= 7).length; $("#k-new").textContent = nf(n7);
    $("#k-sal").textContent = pc(O.filter(o => o.lo || o.tj).length, O.length);
    $("#k-jr").textContent = nf(O.filter(o => o.j).length);
    const h = DATA.history || [];
    if (h.length >= 2) { const a = h[h.length - 2].total, b = h[h.length - 1].total, d = Math.round((b - a) / a * 100); $("#k-delta").textContent = `(${d >= 0 ? "+" : ""}${d} % d'opportunités actives en une semaine)`; }
    $("#brand").href = link("site");
    $$("[data-link]").forEach(a => a.href = link(a.dataset.link));
    const s = DATA.stats || {};
    $("#m-read").textContent = `Les annonces publiées sur Indeed et HelloWork pour treize intitulés de métiers IT, dans toute la France. Lors de la dernière collecte : ${nf(s.lues || 0)} annonces lues. Au total, ${nf(O.length)} opportunités sont sur le radar.${IO.length ? ` Section premium : jobs.ch, qui reprend jobup.ch, pour la Suisse romande (Genève, Vaud, Valais, Neuchâtel, Fribourg, Jura) et Indeed Luxembourg, ${nf(IO.length)} opportunités retenues. Elles n'entrent pas dans les chiffres de la France.` : ""}`;
    $("#m-drop").textContent = `Lors de la dernière collecte : le hors-sujet (${nf(s.hors_sujet || 0)} annonces : commerce, développement, réseaux d'eau ou d'énergie…), les annonces d'écoles présentées comme des offres d'emploi (${nf(s.ecoles || 0)}), les doublons (${nf(s.doublons || 0)}). Et tout ce qui a plus de 30 jours.`;
    if (PREV) {
      const n = O.filter(o => o.p > PREV).length;
      if (n) {
        const d = new Date(PREV + "T00:00:00Z").toLocaleDateString("fr-FR", { day: "numeric", month: "long", timeZone: "UTC" });
        $("#back").style.display = "block"; $("#back").innerHTML = `Bon retour. Depuis votre visite du ${d} : <b>${nf(n)} ${plural(n, "nouvelle opportunité", "nouvelles opportunités")}</b> sur le radar.`;
        $("#f-nv").hidden = false; $("#nv-n").textContent = nf(n);
      }
    }
    saveSel();
    $("#tiles").addEventListener("click", e => { const b = e.target.closest("[data-k]"); if (!b) return; st.k = st.k === b.dataset.k ? "" : b.dataset.k; refresh(); });
    $("#x-k").addEventListener("change", e => { st.k = e.target.value; refresh(); });
    $("#x-jr").addEventListener("change", e => { st.jr = e.target.checked; refresh(); });
    $("#x-go").addEventListener("click", goList); $("#syn-go").addEventListener("click", goList);
    ["#zone", "#x-zone"].forEach(s => $(s).addEventListener("change", e => setZone(e.target.value)));
    [["#f-jr", "jr"], ["#f-sal", "sal"], ["#f-new", "nw"], ["#f-rm", "rm"], ["#f-nv", "nv"]].forEach(([s, k]) => $(s).addEventListener("click", () => { st[k] = !st[k]; refresh(); }));
    $("#f-ct").addEventListener("change", e => { st.ct = e.target.value; refresh(); });
    $("#sort").addEventListener("change", e => { st.sort = e.target.value; renderList(); });
    let tq; $("#f-q").addEventListener("input", e => { clearTimeout(tq); tq = setTimeout(() => { st.q = e.target.value.trim(); refresh(); }, 220); });
    $("#more").addEventListener("click", () => { st.shown += 20; renderList(false); });
    $("#prem-tabs").addEventListener("click", e => { const b = e.target.closest("[data-pco]"); if (!b) return; pst.co = b.dataset.pco; pst.k = ""; renderPremium(); });
    $("#prem-k").addEventListener("click", e => { const b = e.target.closest("[data-pk]"); if (!b) return; pst.k = pst.k === b.dataset.pk ? "" : b.dataset.pk; renderPremium(); });
    $("#prem-more").addEventListener("click", () => { pst.shown += 10; renderPremium(false); });
    const goPrem = () => $("#premium").scrollIntoView({ behavior: "smooth", block: "start" });
    $("#x-prem").addEventListener("click", goPrem);
    const premHash = /^#(premium|suisse|luxembourg|suisse-luxembourg)$/i.test(location.hash || "");
    $("#reset").addEventListener("click", () => { Object.assign(st, { k: "", zone: "", ct: "", jr: false, sal: false, nw: false, rm: false, nv: false, cert: "", q: "" }); refresh(); });
    $("#tab-all").addEventListener("click", () => { st.tab = "all"; renderList(); });
    const showSel = () => { st.tab = "sel"; renderList(); goList(); };
    $("#tab-sel").addEventListener("click", () => { st.tab = "sel"; renderList(); }); $("#open-sel").addEventListener("click", showSel);
    ROOT.addEventListener("click", e => {
      const nl = e.target.closest('[data-link="newsletter"]');
      if (nl && $("#signal")) { e.preventDefault(); $("#signal").scrollIntoView({ behavior: "smooth", block: "start" }); return; }
      const z = e.target.closest("[data-zone]"); if (z) { setZone(st.zone === z.dataset.zone ? "" : z.dataset.zone); return; }
      const c = e.target.closest("[data-cert]"); if (c) { st.cert = st.cert === c.dataset.cert ? "" : c.dataset.cert; st.tab = "all"; refresh(); goList(); return; }
      const q = e.target.closest("[data-q]"); if (q) { st.q = q.dataset.q; st.tab = "all"; refresh(); goList(); return; }
      const x = e.target.closest("[data-clear]"); if (x) { const k = x.dataset.clear; st[k] = ""; refresh(); return; }
      const g = e.target.closest("[data-gp]"); if (g) { openGeneral(g.dataset.gp); return; }
      if (e.target.closest("#dlg")) return;
      const o = e.target.closest("[data-open]"); if (o) { openOffer(o.dataset.open, o.dataset.tab || "cv"); return; }
      const s = e.target.closest("[data-star]"); if (s) { toggleSel(s.dataset.star); return; }
      const t = e.target.closest("[data-status]"); if (t) { const en = SEL[t.dataset.id]; if (en && en.s !== t.dataset.status) { en.s = t.dataset.status; en.ts = TODAY; saveSel(); renderList(false); } return; }
      if (e.target.closest("#copy-sel")) {
        const txt = Object.values(SEL).map(e => `• ${e.t} — ${e.c}${e.v ? " (" + e.v + ")" : ""} — ${(STATUS.find(s => s[0] === e.s) || STATUS[0])[1]} — ${e.u}`).join("\n");
        copyText(txt, "Votre liste est copiée.");
      }
    });
    const tip = $("#tip");
    $("#histo-box").addEventListener("mousemove", e => { const b = e.target.closest("[data-tip]"); if (!b) { tip.style.display = "none"; return; } tip.textContent = b.dataset.tip; tip.style.display = "block"; tip.style.left = Math.min(e.clientX + 12, innerWidth - 220) + "px"; tip.style.top = (e.clientY - 34) + "px"; });
    $("#histo-box").addEventListener("mouseleave", () => tip.style.display = "none");
    $("#share").addEventListener("click", () => {
      const base = (MODE === "site" ? "" : CONFIG.publicUrl) || location.href.split("#")[0], n = LIST.length;
      const txt = `${nf(n)} ${plural(n, "opportunité")} ${st.k ? "en " + CATS[st.k].n.toLowerCase() : "IT"} (${zoneName()}) cette semaine sur le Radar des opportunités IT de Formip : ${base}${location.hash}`;
      const fallback = () => copyText(txt, "Lien et résumé copiés : collez-les où vous voulez.");
      if (navigator.share) { navigator.share({ title: "Radar des opportunités IT", text: txt }).catch(fallback); } else fallback();
    });
    // Sur le site, la barre de filtres se cale sous l'en-tête du site s'il reste collé en haut de l'écran.
    if (MODE === "site" && ROOT.host) {
      const HOST = ROOT.host;
      let queued = false;
      const fit = () => {
        queued = false;
        let top = 0;
        for (const el of document.elementsFromPoint(innerWidth / 2, 2)) {
          if (el === HOST || HOST.contains(el)) continue;
          for (let e = el; e && e !== document.body && e !== document.documentElement; e = e.parentElement) {
            if (e.contains(HOST)) break;
            const pos = getComputedStyle(e).position;
            if (pos === "fixed" || pos === "sticky") {
              const r = e.getBoundingClientRect();
              if (r.top <= 2 && r.bottom > 0 && r.height < innerHeight / 3) top = Math.max(top, Math.round(r.bottom));
              break;
            }
          }
        }
        HOST.style.setProperty("--sticky-top", top + "px");
      };
      addEventListener("scroll", () => { if (!queued) { queued = true; requestAnimationFrame(fit); } }, { passive: true });
      addEventListener("resize", fit);
      fit();
    }
    window.addEventListener("hashchange", () => { const m = /^#(tous|support|reseau|cyber|cloud)-(fr|d[0-9ab]{2,3}|r[a-z]{3})$/i.exec(location.hash || ""); if (!m) return; const k = m[1] === "tous" ? "" : m[1].toLowerCase(), z = m[2].toUpperCase(), zone = z === "FR" ? "" : z[0] === "D" ? "D:" + z.slice(1) : "R:" + z.slice(1); if (k !== st.k || zone !== st.zone) { st.k = k; st.zone = zone; refresh(); } });
    renderPremium();
    refresh();
    if (premHash && IO.length) setTimeout(goPrem, 400);
  })();
}
