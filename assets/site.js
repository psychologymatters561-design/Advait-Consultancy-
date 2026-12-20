/* Advait — site.js. CONFIG is the only block meant to be edited.
   Any value still containing YOUR- is treated as unset; every unset value falls back to WhatsApp. */
const CONFIG = {
  WHATSAPP: "919650650178",
  BOOKING_URL: "https://cal.com/YOUR-HANDLE/ground-session",
  PAYMENT_URL: "https://pages.razorpay.com/YOUR-PAGE",
  WEB3FORMS_KEY: "YOUR-WEB3FORMS-ACCESS-KEY",
  GOOGLE_VERIFY: "", BING_VERIFY: ""
};

(function () {
  "use strict";
  window.ADVAIT = true;
  var d = document, root = d.documentElement;
  var isSet = function (v) { return !!v && v.indexOf("YOUR-") === -1; };
  var wa = function (t) { return "https://wa.me/" + CONFIG.WHATSAPP + "?text=" + encodeURIComponent(t); };
  var store = {
    get: function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode */ } }
  };
  var $ = function (s, c) { return (c || d).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || d).querySelectorAll(s)); };
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };

  /* search engine verification, only when set in CONFIG */
  [["google-site-verification", CONFIG.GOOGLE_VERIFY], ["msvalidate.01", CONFIG.BING_VERIFY]].forEach(function (p) {
    if (p[1]) { var m = d.createElement("meta"); m.name = p[0]; m.content = p[1]; d.head.appendChild(m); }
  });

  /* WhatsApp links follow CONFIG */
  $$("[data-wa]").forEach(function (a) { a.href = wa(a.getAttribute("data-wa")); });

  /* New Delhi clock */
  var clocks = $$("[data-clock]");
  if (clocks.length && window.Intl) {
    var fmt = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: "Asia/Kolkata" });
    var tick = function () {
      var t = "New Delhi " + fmt.format(new Date()) + " IST";
      clocks.forEach(function (c) { if (c.textContent !== t) c.textContent = t; });
    };
    tick(); setInterval(tick, 15000);
  }

  /* theme */
  var mq = window.matchMedia ? matchMedia("(prefers-color-scheme: dark)") : { matches: false };
  var effective = function () { return root.getAttribute("data-theme") || (mq.matches ? "dark" : "light"); };
  var toggles = $$("[data-theme-toggle]");
  var label = function () {
    var dark = effective() === "dark";
    toggles.forEach(function (b) { b.textContent = dark ? "Light paper" : "Dark paper"; b.setAttribute("aria-pressed", String(dark)); });
  };
  toggles.forEach(function (b) {
    b.addEventListener("click", function () {
      var next = effective() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next); store.set("advait-theme", next); label();
    });
  });
  label();

  /* mobile menu */
  var nav = $(".nav"), menuBtn = $(".menu-btn");
  if (nav && menuBtn) {
    var setMenu = function (open) { nav.classList.toggle("open", open); menuBtn.setAttribute("aria-expanded", String(open)); menuBtn.textContent = open ? "Close" : "Menu"; };
    menuBtn.addEventListener("click", function () { setMenu(!nav.classList.contains("open")); });
    d.addEventListener("keydown", function (e) { if (e.key === "Escape" && nav.classList.contains("open")) { setMenu(false); menuBtn.focus(); } });
  }

  /* fade-up reveal */
  var reveal = $$(".rv");
  reveal.forEach(function (e) { /* siblings arrive one after another */
    if (e.style.getPropertyValue("--i")) return;
    var n = 0, s = e.previousElementSibling;
    while (s) { if (s.classList.contains("rv")) n++; s = s.previousElementSibling; }
    e.style.setProperty("--i", n);
  });
  var reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce || !("IntersectionObserver" in window)) {
    reveal.forEach(function (e) { e.classList.add("in"); });
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { threshold: 0.12 });
    reveal.forEach(function (e) { io.observe(e); });
  }

  /* Web3Forms; resolves false when the key is unset or the request fails */
  function send(data) {
    if (!isSet(CONFIG.WEB3FORMS_KEY)) return Promise.resolve(false);
    data.access_key = CONFIG.WEB3FORMS_KEY;
    return fetch("https://api.web3forms.com/submit", {
      method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" }, body: JSON.stringify(data)
    }).then(function (r) { return r.json(); }).then(function (j) { return !!j.success; }).catch(function () { return false; });
  }
  function waFallback(statusEl, text) {
    var href = wa(text);
    statusEl.innerHTML = 'To finish, send it on WhatsApp: <a href="' + href + '" rel="noopener">open the prefilled message →</a>';
    return href;
  }

  /* monthly study */
  $$("form[data-study]").forEach(function (f) {
    f.addEventListener("submit", function (e) {
      e.preventDefault();
      var email = f.email.value.trim(), st = $("[data-status]", f);
      var msg = "Please add me to Advait's monthly study: " + email;
      if (!isSet(CONFIG.WEB3FORMS_KEY)) { window.open(waFallback(st, msg), "_blank", "noopener"); return; }
      st.textContent = "Sending…";
      send({ subject: "Monthly study: new reader", from_name: "advaitconsultancy.in", email: email }).then(function (ok) {
        if (ok) { st.textContent = "Noted. The next study will reach you."; f.reset(); } else { waFallback(st, msg); }
      });
    });
  });

  /* tabs: audiences and fees; arrow keys move between tabs */
  $$("[data-tabs]").forEach(function (box) {
    var tabs = $$("[role=tab]", box);
    var show = function (t, focus) {
      tabs.forEach(function (x) {
        var on = x === t;
        x.setAttribute("aria-selected", String(on)); x.tabIndex = on ? 0 : -1;
        var p = d.getElementById(x.getAttribute("aria-controls"));
        if (p) p.hidden = !on;
      });
      if (focus) t.focus();
    };
    tabs.forEach(function (t, i) {
      t.addEventListener("click", function () { show(t); });
      t.addEventListener("keydown", function (e) {
        var k = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (k) { e.preventDefault(); show(tabs[(i + k + tabs.length) % tabs.length], true); }
      });
    });
  });

  /* the growth system: one part lit at a time; it moves on by itself until someone chooses */
  $$("[data-fw]").forEach(function (fw) {
    var nodes = $$(".fw-node", fw), says = $$("[data-say]", fw), cards = $$(".gcard");
    var cur = -1, auto = !reduce, timer = 0;
    var light = function (i) {
      if (i === cur) return;
      cur = i;
      nodes.forEach(function (n, k) { n.classList.toggle("on", k === i); });
      says.forEach(function (s, k) { s.hidden = k !== i; });
      cards.forEach(function (c) { c.classList.toggle("on", +c.getAttribute("data-i") === i); });
    };
    var stop = function () { auto = false; clearInterval(timer); };
    nodes.forEach(function (n, k) {
      n.addEventListener("mouseenter", function () { stop(); light(k); });
      n.addEventListener("focus", function () { stop(); light(k); });
      n.addEventListener("click", function () { stop(); light(k); });
    });
    cards.forEach(function (c) {
      c.addEventListener("mouseenter", function () { var k = +c.getAttribute("data-i"); if (k < nodes.length) { stop(); light(k); } });
    });
    light(0);
    if (auto && "IntersectionObserver" in window) {
      var io2 = new IntersectionObserver(function (en) {
        if (en[0].isIntersecting && auto && !timer) timer = setInterval(function () { light((cur + 1) % nodes.length); }, 2600);
        else if (!en[0].isIntersecting && timer) { clearInterval(timer); timer = 0; }
      }, { threshold: 0.3 });
      io2.observe(fw);
    }
  });

  /* principles: numbers count up once, when seen */
  $$("[data-count]").forEach(function (el) {
    var n = +el.getAttribute("data-count");
    if (reduce || !n || !("IntersectionObserver" in window)) return;
    el.textContent = "0";
    var io3 = new IntersectionObserver(function (en) {
      if (!en[0].isIntersecting) return;
      io3.disconnect();
      var t0 = performance.now(), dur = 1400;
      (function step(t) {
        var q = Math.min(1, (t - t0) / dur);
        el.textContent = Math.round(n * (1 - Math.pow(1 - q, 3))).toLocaleString("en-IN");
        if (q < 1) requestAnimationFrame(step);
      })(t0);
    }, { threshold: 0.6 });
    io3.observe(el);
  });

  /* contents rail: the section being read is marked */
  var tocLinks = $$(".toc a");
  if (tocLinks.length && "IntersectionObserver" in window) {
    var secs = tocLinks.map(function (a) { return d.getElementById(a.getAttribute("href").slice(1)); });
    var io4 = new IntersectionObserver(function (en) {
      en.forEach(function (e) {
        if (!e.isIntersecting) return;
        var k = secs.indexOf(e.target);
        tocLinks.forEach(function (a, i) { a.classList.toggle("on", i === k); });
      });
    }, { rootMargin: "-30% 0px -60% 0px" });
    secs.forEach(function (s) { if (s) io4.observe(s); });
  }

  /* growth audit form: Web3Forms when set, otherwise a prefilled WhatsApp message */
  $$("form[data-mform]").forEach(function (f) {
    f.addEventListener("submit", function (e) {
      e.preventDefault();
      var st = $("[data-status]", f);
      var missing = $$("[required]", f).filter(function (i) { return !i.value.trim(); });
      if (missing.length) {
        st.textContent = missing.length === 1 ? "One field is still empty." : missing.length + " fields are still empty.";
        missing[0].focus(); return;
      }
      var v = function (k) { return f.elements[k].value.trim(); };
      var msg = "Hello Advait. I would like the free growth audit.\nName: " + v("name") + "\nCompany: " + v("brand") +
        "\nWebsite or product: " + v("product") + "\nNeed: " + v("channel") + "\nWhatsApp: " + v("phone");
      if (!isSet(CONFIG.WEB3FORMS_KEY)) { window.open(waFallback(st, msg), "_blank", "noopener"); return; }
      st.textContent = "Sending…";
      send({ subject: "Growth audit: " + v("brand"), from_name: "advaitconsultancy.in", name: v("name"), company: v("brand"),
        website: v("product"), need: v("channel"), phone: v("phone") }).then(function (ok) {
        if (ok) { st.textContent = "Received. We will reply on WhatsApp with your audit."; f.reset(); } else { waFallback(st, msg); }
      });
    });
  });


  /* Practice switcher: one practice open at a time, its services thrown out from the centre */
  $$("[data-px]").forEach(function (px) {
    var tabs = $$(".px-tab", px), panels = $$(".px-p", px), busy = false, NS = "http://www.w3.org/2000/svg";
    var still = reduce || !("IntersectionObserver" in window);
    function measure(p) {
      var hub = $(".px-hub", p), cards = $$(".px-c", p), svg = $(".px-lines", p);
      if (!hub) return;
      /* layout boxes, not transformed ones: offsets ignore the collapsed state */
      var hx = hub.offsetLeft + hub.offsetWidth / 2, hy = hub.offsetTop + hub.offsetHeight / 2;
      var far = 0, list = cards.map(function (c) {
        var cx = c.offsetLeft + c.offsetWidth / 2, cy = c.offsetTop + c.offsetHeight / 2;
        var dist = Math.hypot(hx - cx, hy - cy); far = Math.max(far, dist);
        return { c: c, cx: cx, cy: cy, dist: dist };
      });
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      var lined = getComputedStyle(svg).display !== "none";
      list.forEach(function (o) {
        o.c.style.setProperty("--dx", (hx - o.cx) + "px");
        o.c.style.setProperty("--dy", (hy - o.cy) + "px");
        o.c.style.setProperty("--rot", ((o.cx < hx ? -1 : 1) * 8) + "deg");
        o.c.dataset.d = Math.round(90 + (o.dist / (far || 1)) * 420);
        o.c.dataset.d2 = Math.round((1 - o.dist / (far || 1)) * 160);
        if (!lined) return;
        var x1 = hx, y1 = hy, x2 = o.cx, y2 = o.cy;
        var path = document.createElementNS(NS, "path"), mx = (x1 + x2) / 2;
        path.setAttribute("d", "M" + x1 + " " + y1 + " C" + mx + " " + y1 + " " + mx + " " + y2 + " " + x2 + " " + y2);
        path.dataset.n = o.c.dataset.n;
        svg.appendChild(path);
        var len = path.getTotalLength ? path.getTotalLength() : 600;
        path.style.strokeDasharray = len; path.style.strokeDashoffset = p.classList.contains("open") ? 0 : len;
        path.style.transitionDelay = (+o.c.dataset.d + 250) + "ms";
        var dot = document.createElementNS(NS, "circle");
        dot.setAttribute("cx", x2 + (x1 - x2) * 0.18); dot.setAttribute("cy", y2 + (y1 - y2) * 0.18); dot.setAttribute("r", 2.2);
        svg.appendChild(dot);
      });
    }
    function open(p) {
      p.hidden = false; p.classList.remove("shut", "open");
      measure(p);
      $$(".px-c", p).forEach(function (c) { c.style.setProperty("--d", c.dataset.d); });
      void p.offsetWidth;
      p.classList.add("open");
      $$(".px-lines path", p).forEach(function (l) { l.style.strokeDashoffset = 0; });
      setTimeout(function () { $$(".px-c", p).forEach(function (c) { c.style.setProperty("--d", 0); }); }, 1600);
    }
    function show(k, focus) {
      if (busy || px.dataset.on === k) return;
      var cur = panels.filter(function (p) { return !p.hidden; })[0];
      var next = panels.filter(function (p) { return p.dataset.k === k; })[0];
      px.dataset.on = k; d.body.dataset.mode = k;
      d.dispatchEvent(new CustomEvent("px:mode", { detail: k }));
      tabs.forEach(function (t) {
        var on = t.dataset.k === k;
        t.setAttribute("aria-selected", on); t.tabIndex = on ? 0 : -1;
        if (on && focus) t.focus();
      });
      if (still || !cur) { panels.forEach(function (p) { p.hidden = p !== next; p.classList.add("open"); }); measure(next); return; }
      busy = true;
      $$(".px-c", cur).forEach(function (c) { c.style.setProperty("--d2", c.dataset.d2); });
      cur.classList.remove("open"); cur.classList.add("shut");
      $$(".px-lines path", cur).forEach(function (l) { l.style.transitionDelay = "0ms"; l.style.strokeDashoffset = l.style.strokeDasharray; });
      setTimeout(function () { cur.hidden = true; cur.classList.remove("shut"); open(next); busy = false; }, 520);
    }
    tabs.forEach(function (t, i) {
      t.addEventListener("click", function () { show(t.dataset.k); });
      t.addEventListener("keydown", function (e) {
        var n = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (n) { e.preventDefault(); show(tabs[(i + n + tabs.length) % tabs.length].dataset.k, true); }
      });
    });
    $$(".px-c", px).forEach(function (c) {
      c.addEventListener("pointermove", function (e) {
        var r = c.getBoundingClientRect();
        c.style.setProperty("--mx", (e.clientX - r.left) + "px"); c.style.setProperty("--my", (e.clientY - r.y) + "px");
      });
      var lit = function (on) { return function () {
        var l = c.closest(".px-p").querySelector('.px-lines path[data-n="' + c.dataset.n + '"]'); if (l) l.classList.toggle("lit", on);
      }; };
      c.addEventListener("pointerenter", lit(true)); c.addEventListener("pointerleave", lit(false));
      c.addEventListener("focus", lit(true)); c.addEventListener("blur", lit(false));
    });
    var first = panels[0];
    px.dataset.on = first.dataset.k; d.body.dataset.mode = first.dataset.k;
    d.addEventListener("px:set", function (e) { show(e.detail); });
    if (still) { first.classList.add("open"); measure(first); }
    else {
      var io5 = new IntersectionObserver(function (en) {
        if (en[0].isIntersecting) { io5.disconnect(); open(first); }
      }, { threshold: 0.12 });
      io5.observe(px.querySelector(".px-stage"));
    }
    var rt;
    window.addEventListener("resize", function () {
      clearTimeout(rt);
      rt = setTimeout(function () { panels.forEach(function (p) { if (!p.hidden && p.classList.contains("open")) measure(p); }); }, 200);
    });
  });


  /* Mode pill, the pinned method rail and the drifting background */
  (function () {
    var px = $("[data-px]");
    if (!px) return;
    var single = px.hasAttribute("data-single");
    var names = { re: "Real estate", mk: "Brand & Growth" };
    var pill = d.createElement("div");
    pill.className = "mode-pill"; pill.setAttribute("role", "group"); pill.setAttribute("aria-label", "Practice shown");
    pill.innerHTML = '<span class="mp-ind"></span><button type="button" data-k="re">Real estate</button><button type="button" data-k="mk">Brand &amp; Growth</button>';
    if (!single) d.body.appendChild(pill);
    function mark(k) { $$("button", pill).forEach(function (b) { b.setAttribute("aria-pressed", b.dataset.k === k); }); pill.dataset.on = k; }
    mark(d.body.dataset.mode || "re");
    d.addEventListener("px:mode", function (e) { mark(e.detail); });
    $$("button", pill).forEach(function (b) {
      b.addEventListener("click", function () { d.dispatchEvent(new CustomEvent("px:set", { detail: b.dataset.k })); });
    });
    var foot = $(".foot"), env = $(".env"), wide = window.matchMedia("(min-width: 901px)"), rails = $$(".mt");
    var ticking = false;
    function frame() {
      ticking = false;
      var vh = window.innerHeight, pr = px.getBoundingClientRect(), fr = foot ? foot.getBoundingClientRect().y : 1e9;
      if (!single) pill.classList.toggle("on", pr.bottom < vh * 0.4 && fr > vh * 0.9);
      if (env) env.style.setProperty("--sy", (window.scrollY * -0.08).toFixed(1) + "px");
      rails.forEach(function (m) {
        if (!m.offsetParent) return;
        var r = m.getBoundingClientRect(), track = $(".mt-track", m), bar = $(".mt-bar i", m);
        if (!wide.matches || reduce) { track.style.transform = ""; return; }
        var span = r.height - vh, q = Math.min(1, Math.max(0, -r.y / (span || 1)));
        var dist = Math.max(0, track.scrollWidth - m.clientWidth + 64);
        track.style.transform = "translate3d(" + (-dist * q).toFixed(1) + "px,0,0)";
        if (bar) bar.style.transform = "scaleX(" + q.toFixed(3) + ")";
        var cs = $$(".mt-c", m), act = Math.min(cs.length - 1, Math.floor(q * cs.length));
        cs.forEach(function (c, i) { c.classList.toggle("lit", i <= act); });
      });
    }
    function req() { if (!ticking) { ticking = true; requestAnimationFrame(frame); } }
    window.addEventListener("scroll", req, { passive: true });
    window.addEventListener("resize", req);
    d.addEventListener("px:mode", function () { setTimeout(req, 60); });
    req();
  })();

  /* Before we speak: six questions */
  var E = $("[data-engage]");
  if (!E) return;
  var Q = [
    ["How long can this capital rest in land?", [["Under three years", "x"], ["Three to five years", 1], ["Five to ten years", 2], ["Longer", 2]]],
    ["Roughly what are you considering placing?", [["Under ₹50 lakh", "x"], ["₹50 lakh – ₹2 crore", 1], ["₹2 – 10 crore", 2], ["Above ₹10 crore", 2], ["We hold land; we need a plan, not capital", 2]]],
    ["What role would you like?", [["Tell me what to buy", 0], ["Build with partners and be part of it", 2], ["Own it; let specialists run it", 2]]],
    ["Might this money need to come back within two years?", [["Quite possibly", "x"], ["Some of it, perhaps", 1], ["No, it is patient", 2]]],
    ["What should the land become?", [["Whatever appreciates fastest", 1], ["Something that earns while it appreciates", 2], ["A place people travel to, held for the family", 2]]],
    ["If the land fails our read, do you want to hear it?", [["Yes — that is why one takes counsel", 2], ["I'd rather move quickly", "x"]]]
  ];
  var stage = $(".eng-stage", E), bar = $(".eng-bar span", E), count = $(".eng-count", E);
  var step = 0, ans = [];

  function summary() {
    return Q.map(function (q, k) { return (k + 1) + ". " + q[0] + " " + q[1][ans[k]][0]; }).join("\n");
  }
  function focusHead() { var h = $("h2", stage); if (h) h.focus(); }

  function ask() {
    var q = Q[step];
    bar.style.width = (step / Q.length * 100) + "%";
    count.textContent = "Question " + (step + 1) + " of " + Q.length;
    stage.innerHTML = '<h2 class="eng-q" tabindex="-1">' + esc(q[0]) + "</h2>" +
      '<div class="eng-opts" role="group" aria-label="' + esc(q[0]) + '">' +
      q[1].map(function (o, i) { return '<button type="button" class="opt" data-i="' + i + '" aria-pressed="' + (ans[step] === i) + '">' + esc(o[0]) + "</button>"; }).join("") +
      "</div>" + (step > 0 ? '<button type="button" class="linkbtn" data-back>← Back</button>' : "");
    focusHead();
  }

  function outcome() {
    var vals = ans.map(function (a, k) { return Q[k][1][a][1]; });
    var hard = vals.indexOf("x") !== -1;
    var score = hard ? 0 : vals.reduce(function (s, v) { return s + v; }, 0);
    var kind = hard ? "not" : (score >= 10 ? "fit" : "notyet");
    store.set("advait-engage", JSON.stringify({ outcome: kind, score: score, at: new Date().toISOString() }));
    bar.style.width = "100%";
    count.textContent = "Six of six";
    var again = '<p><button type="button" class="linkbtn" data-restart>Answer again</button></p>';
    if (kind === "not") {
      stage.innerHTML = '<h2 class="eng-q" tabindex="-1">Not our mandate</h2>' +
        "<p>From your answers, what you need is shorter, more liquid or faster than the way we work. Early exits from land do happen; we simply don't design for them. Our research is open to you — no follow-up, no pitch.</p>" +
        '<div class="btns"><a class="btn btn-line" href="/notes/">Read the Notes</a><a class="btn btn-line" href="/desk/">Open the Corridor Desk</a></div>' + again;
    } else if (kind === "notyet") {
      stage.innerHTML = '<h2 class="eng-q" tabindex="-1">Not yet</h2>' +
        "<p>Your answers sit between the way we work and the way you would like to. That is a fair place to be. Read the Notes for a while; if your view changes, write one line on WhatsApp.</p>" +
        '<div class="btns"><a class="btn btn-line" href="/notes/">Read the Notes</a><a class="btn btn-line" href="' + wa("Hello Advait. My view has changed since I answered the six questions.") + '" rel="noopener">Write one line on WhatsApp</a></div>' + again;
    } else {
      var book = isSet(CONFIG.BOOKING_URL) ? CONFIG.BOOKING_URL : wa("Hello Advait. I would like a Ground Session (₹15,000, credited against any mandate).\n\nMy answers:\n" + summary());
      var pay = isSet(CONFIG.PAYMENT_URL) ? '<a class="btn btn-line" href="' + esc(CONFIG.PAYMENT_URL) + '" rel="noopener">Settle the session fee</a>' : "";
      stage.innerHTML = '<h2 class="eng-q" tabindex="-1">Likely fit</h2>' +
        "<p>The next step is a Ground Session: 60 to 75 minutes on your land, at your premises or by video. The fee is ₹15,000, credited in full against any mandate. Send a short brief first, or go straight to a time.</p>" +
        '<form data-brief novalidate>' +
        '<label class="mono" for="b-name">Name</label><input id="b-name" name="name" autocomplete="name" required>' +
        '<label class="mono" for="b-wa">WhatsApp number</label><input id="b-wa" name="whatsapp" type="tel" autocomplete="tel" inputmode="tel" required>' +
        '<label class="mono" for="b-email">Email</label><input id="b-email" name="email" type="email" autocomplete="email" required>' +
        '<label class="mono" for="b-line">One line on what, and where</label><input id="b-line" name="line" required placeholder="Eleven acres near Sohna; a developer has written to us.">' +
        '<div class="btns"><button class="btn btn-solid" type="submit">Send the brief →</button><a class="btn btn-line" href="' + esc(book) + '" rel="noopener">Book the session</a>' + pay + "</div>" +
        '<p class="small" data-status role="status">Your brief goes only to the Principal.</p></form>' + again;
      var f = $("form", stage);
      f.addEventListener("submit", function (e) {
        e.preventDefault();
        var st = $("[data-status]", f);
        if (!f.checkValidity()) { st.textContent = "Please fill in all four fields."; var bad = $(":invalid", f); if (bad) bad.focus(); return; }
        var el = function (n) { return f.elements.namedItem(n).value.trim(); };
        var v = { name: el("name"), whatsapp: el("whatsapp"), email: el("email"), line: el("line") };
        var text = "Brief for Advait\nName: " + v.name + "\nWhatsApp: " + v.whatsapp + "\nEmail: " + v.email + "\nWhat and where: " + v.line + "\n\nSix questions (score " + score + "):\n" + summary();
        if (!isSet(CONFIG.WEB3FORMS_KEY)) { window.open(waFallback(st, text), "_blank", "noopener"); return; }
        st.textContent = "Sending…";
        send({ subject: "Brief: " + v.name, from_name: "advaitconsultancy.in", name: v.name, email: v.email, whatsapp: v.whatsapp, brief: v.line, score: score, answers: summary() })
          .then(function (ok) { if (ok) { st.textContent = "Received. The Principal will write to you within two working days."; f.reset(); } else { waFallback(st, text); } });
      });
    }
    focusHead();
  }

  E.addEventListener("click", function (e) {
    var t = e.target.closest ? e.target.closest("button") : null;
    if (!t) return;
    if (t.hasAttribute("data-start") || t.hasAttribute("data-restart")) { step = 0; ans = []; ask(); }
    else if (t.hasAttribute("data-back")) { step = Math.max(0, step - 1); ask(); }
    else if (t.hasAttribute("data-i")) {
      ans[step] = Number(t.getAttribute("data-i"));
      ans.length = step + 1;
      step++;
      if (step < Q.length) ask(); else outcome();
    }
  });
})();
