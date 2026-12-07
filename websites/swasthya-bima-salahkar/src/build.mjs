// Generates the static site into the folder above src/. Run: node src/build.mjs
import { writeFileSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { BRAND, SERVICES, PLANS, CHECKLIST } from "./content.mjs";

const OUT = join(dirname(fileURLToPath(import.meta.url)), "..");
const svc = slug => SERVICES.find(s => s.slug === slug);
const plansOf = slug => PLANS.filter(p => p.service === slug);

// ---------- Icons ----------
const P = {
  heart: '<path d="M19 14c1.5-1.5 3-3.2 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.8 0-3 .5-4.5 2-1.5-1.5-2.7-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4 3 5.5l7 7z"/><path d="M3.2 12H9l1.5-3 3 6 1.5-3h5.8"/>',
  family: '<circle cx="9" cy="7" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M14 20c0-2.5 1.3-4.5 3-4.5s4 1.8 4 4.5"/>',
  car: '<path d="M5 17h14M3 13l2-6h14l2 6v4H3z"/><circle cx="7.5" cy="17" r="2"/><circle cx="16.5" cy="17" r="2"/>',
  plane: '<path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-8 8-8s8 3.6 8 8"/>',
  senior: '<circle cx="11" cy="5" r="2.5"/><path d="M11 8v6l-3 7M11 14l3 7M8 11h6M17 11v10"/>',
  pulse: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
  layers: '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5M2 12l10 5 10-5"/>',
  baby: '<circle cx="12" cy="9" r="5"/><path d="M10 9h.01M14 9h.01M10.5 11.5a2 2 0 0 0 3 0M7 21c0-2.8 2.2-5 5-5s5 2.2 5 5"/>',
  shield: '<path d="M12 2l8 3v6c0 5-3.4 9.3-8 11-4.6-1.7-8-6-8-11V5z"/><path d="m9 12 2 2 4-4"/>',
  grad: '<path d="M22 10 12 5 2 10l10 5 10-5z"/><path d="M6 12v5c3 2 9 2 12 0v-5"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  coins: '<circle cx="8" cy="8" r="6"/><path d="M18.1 10.4A6 6 0 1 1 10.3 18M7 6h1v4"/>',
  bike: '<circle cx="5.5" cy="17" r="3.5"/><circle cx="18.5" cy="17" r="3.5"/><path d="M15 6h2l3 11M5.5 17 9 10h6l-3 7M9 10 8 7H6"/>',
  truck: '<path d="M1 4h13v12H1zM14 8h4l4 4v4h-8"/><circle cx="5.5" cy="18.5" r="2"/><circle cx="18.5" cy="18.5" r="2"/>',
  globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"/>',
  map: '<path d="M9 3 3 6v15l6-3 6 3 6-3V3l-6 3z"/><path d="M9 3v15M15 6v15"/>',
  claim: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M9 15l2 2 4-4"/>',
  hospital: '<path d="M3 21h18M5 21V7l7-4 7 4v14M9 21v-6h6v6M12 7v4M10 9h4"/>',
  refresh: '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
  phone: '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/>',
  chat: '<path d="M21 11.5a8.4 8.4 0 0 1-12.3 7.4L3 21l1.9-5.6A8.4 8.4 0 1 1 21 11.5z"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
};
const icon = (n, s = 26, sw = 2) => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[n]}</svg>`;
const WA = '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.3 14.2c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .1-3.3-.8-2.8-1.1-4.5-3.9-4.7-4.1-.1-.2-1.1-1.5-1.1-2.8 0-1.3.7-2 1-2.3.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 2c.1.2.1.4 0 .5l-.4.6-.4.4c-.1.1-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.3 2.4 1.5.3.1.5.1.6-.1l.9-1c.2-.3.4-.2.6-.1l1.9.9c.3.1.5.2.5.3.1.2.1.7-.1 1.3z"/></svg>';
const LOGO = `<svg width="42" height="42" viewBox="0 0 42 42" aria-hidden="true"><rect width="42" height="42" rx="13" fill="#0f5c4f"/><path d="M21 9l10 3.6v7.6c0 6.3-4.2 10.9-10 12.8-5.8-1.9-10-6.5-10-12.8v-7.6L21 9z" fill="none" stroke="#fff" stroke-width="2"/><path d="M21 26.2s-5.2-3.1-5.2-6.6a2.9 2.9 0 0 1 5.2-1.8 2.9 2.9 0 0 1 5.2 1.8c0 3.5-5.2 6.6-5.2 6.6z" fill="#ffb15c"/></svg>`;

const waBtn = (label, msg, cls = "btn btn-wa") => `<a class="${cls} js-wa" href="#" data-msg="${msg}">${WA}${label}</a>`;
const callBtn = (label = "Call us", cls = "btn btn-ghost") => `<a class="${cls} js-call" href="#">${icon("phone", 18)}${label}</a>`;

// ---------- Layout ----------
const pages = [];
function layout({ file, title, desc, active, body }) {
  pages.push({ id: file === "index.html" ? "home" : file.replace(/\.html$/, ""), title, desc, active: active || "", body });
}

function chrome() {
  const navServices = SERVICES.map(s => `
      <div class="nav-item">
        <a href="${s.slug}.html" data-nav="${s.slug}">${s.short}</a>
        <div class="drop">${plansOf(s.slug).map(p => `<a href="${p.slug}.html">${p.name}</a>`).join("")}<a class="all" href="${s.slug}.html">All ${s.name} →</a></div>
      </div>`).join("");
  const mobileNav = SERVICES.map(s => `<h4>${s.name}</h4><a class="top" href="${s.slug}.html">Overview</a>${plansOf(s.slug).map(p => `<a href="${p.slug}.html">${p.name}</a>`).join("")}`).join("");
  const footCols = SERVICES.map(s => `<div><h5>${s.name}</h5><ul>${plansOf(s.slug).map(p => `<li><a href="${p.slug}.html">${p.name}</a></li>`).join("")}</ul></div>`).join("");
  const header = `
<header>
  <div class="wrap nav">
    <a href="index.html" class="brand" aria-label="${BRAND.name} home">${LOGO}<div class="brand-name">${BRAND.name}<small>${BRAND.tagline}</small></div></a>
    <nav class="nav-links" aria-label="Main">${navServices}
      <div class="nav-item"><a href="claim-assistance.html" data-nav="claims">Claims</a></div>
      <div class="nav-item"><a href="contact.html" data-nav="contact">Contact</a></div>
    </nav>
    <div class="nav-cta">
      ${waBtn("<span>WhatsApp us</span>", "Hello! I'd like some advice on insurance.")}
      <button class="burger" aria-label="Open menu" aria-expanded="false">${icon("menu", 22)}</button>
    </div>
  </div>
</header>
<nav class="mnav" aria-label="Mobile">
  <a class="top" href="index.html">Home</a>${mobileNav}
  <h4>More</h4><a href="claim-assistance.html">Claim Assistance</a><a href="contact.html">Contact</a>
</nav>`;
  const footer = `
<footer>
  <div class="wrap">
    <div class="foot">
      <div>
        <div class="brand-name" style="color:var(--ink)">${BRAND.name}<small>${BRAND.tagline}</small></div>
        <p style="margin-top:12px;max-width:320px">Honest, transparent insurance advice for your whole family. 50+ insurers · 150+ policies · 100% transparency.</p>
        <p style="margin-top:12px"><a class="js-call js-phone-text" href="#">+91 XXXXX XXXXX</a><br><a href="claim-assistance.html">Claim assistance</a> · <a href="contact.html">Contact</a></p>
        <div class="socials">
          <a href="${BRAND.instagram}" target="_blank" rel="noopener" aria-label="Instagram"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/></svg></a>
          <a href="${BRAND.facebook}" target="_blank" rel="noopener" aria-label="Facebook"><svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M14 8h3V4h-3a4 4 0 0 0-4 4v2H8v4h2v8h4v-8h3l1-4h-4V8z"/></svg></a>
          <a class="js-wa" href="#" data-msg="Hello!" aria-label="WhatsApp">${WA}</a>
        </div>
      </div>
      ${footCols}
    </div>
    <p class="disclaimer">Insurance is the subject matter of solicitation. Coverage, premiums, benefits and claims are subject to the terms, conditions and exclusions of the respective insurer's policy. Tax benefits are subject to prevailing tax laws. Please read the sales brochure carefully before concluding a sale. [IRDAI registration no. — to be added]</p>
    <p class="disclaimer">© <span class="js-yr"></span> ${BRAND.name}. All rights reserved.</p>
  </div>
</footer>
<a class="fab js-wa" href="#" data-msg="Hello! I'd like some advice on insurance." aria-label="Chat on WhatsApp">${WA.replace(/20/g, "28")}</a>
<div class="mbar">${callBtn("Call")}${waBtn("WhatsApp", "Hello! I'd like some advice on insurance.")}</div>`;
  return { header, footer };
}

// ---------- Reusable blocks ----------
const crumbs = items => `<nav class="crumbs" aria-label="Breadcrumb">${items.map(([l, h], i) =>
  (h ? `<a href="${h}">${l}</a>` : `<span aria-current="page">${l}</span>`) + (i < items.length - 1 ? '<span aria-hidden="true">/</span>' : "")).join("")}</nav>`;

const faqBlock = (items, heading = "Frequently asked questions") => `
  <section>
    <div class="wrap faq-grid">
      <div><span class="eyebrow">FAQ</span><h2>${heading}</h2><p class="lead">Can't find your question here? Message us on WhatsApp and we'll answer it.</p></div>
      <div class="faq">${items.map(([q, a], i) => `<details${i === 0 ? " open" : ""}><summary>${q}</summary><p>${a}</p></details>`).join("")}</div>
    </div>
  </section>`;

const finalCta = (h, p, msg) => `
  <section style="padding-top:0">
    <div class="wrap"><div class="final reveal">
      <span class="eyebrow">Free advice</span>
      <h2>${h}</h2>
      <p class="lead">${p}</p>
      <div class="cta-row">${waBtn("Get free advice on WhatsApp", msg)}${callBtn()}</div>
    </div></div>
  </section>`;

const steps = `
  <section>
    <div class="wrap">
      <span class="eyebrow">How it works</span>
      <h2>Three simple steps</h2>
      <div class="steps">
        <div class="step reveal"><div class="n">01</div><h3>Tell us your needs</h3><p>Your family, ages, city and budget, in a 2-minute WhatsApp chat or call.</p></div>
        <div class="step reveal"><div class="n">02</div><h3>We compare for you</h3><p>We shortlist the best 3 options from 50+ insurers, with a clear side-by-side comparison.</p></div>
        <div class="step reveal"><div class="n">03</div><h3>You choose, we stay with you</h3><p>From buying the policy to renewals and claims, your advisor is with you at every step.</p></div>
      </div>
    </div>
  </section>`;

const claimFeature = `
  <section style="padding-top:0">
    <div class="wrap"><div class="feature">
      <div>
        <span class="eyebrow">Claim support</span>
        <h2>Selling a policy is easy. Standing by you at claim time is the real job.</h2>
        <p class="lead">When someone is in hospital, the last thing you need is forms and phone calls. We guide you from documents to settlement.</p>
        <div class="cta-row"><a class="btn btn-light" href="claim-assistance.html">How claim support works →</a></div>
      </div>
      <div class="flist">
        <div class="fitem"><div class="ic">${icon("claim", 20)}</div><div><h4>Documents checklist</h4><p>Know exactly which papers you need, before you need them.</p></div></div>
        <div class="fitem"><div class="ic">${icon("hospital", 20)}</div><div><h4>Cashless coordination</h4><p>We follow up with the hospital's TPA desk for you.</p></div></div>
        <div class="fitem"><div class="ic">${icon("refresh", 20)}</div><div><h4>Reimbursement &amp; renewals</h4><p>From submitting bills to renewal reminders on time.</p></div></div>
      </div>
    </div></div>
  </section>`;

const enquiryForm = (heading, sub, intro, extra = "") => `
  <form class="finder" data-wa="${intro}" aria-label="Enquiry form">
    <span class="finder-tag">FREE QUOTE</span>
    <h3>${heading}</h3>
    <p class="sub">${sub}</p>
    <div class="field row2">
      <div><label for="f-name">Your name</label><input id="f-name" data-q="Name" type="text" placeholder="e.g. Rahul Sharma" autocomplete="name"></div>
      <div><label for="f-city">City</label><input id="f-city" data-q="City" type="text" placeholder="e.g. Patna"></div>
    </div>
    ${extra}
    <button class="btn btn-wa" type="submit">${WA}Get my quote on WhatsApp</button>
    <p class="fine">No charges · No spam calls · Your details stay private</p>
  </form>`;

const serviceExtra = {
  "health-insurance": `
    <div class="field"><span class="lbl">Who needs cover?</span><div class="chips" data-q="Cover for" data-multi="true"><button type="button" class="chip" aria-pressed="true">Self</button><button type="button" class="chip" aria-pressed="false">Spouse</button><button type="button" class="chip" aria-pressed="false">Kids</button><button type="button" class="chip" aria-pressed="false">Parents</button></div></div>
    <div class="field row2"><div><label for="f-age">Age of eldest member</label><input id="f-age" data-q="Eldest age" type="number" min="1" max="99" placeholder="e.g. 45" inputmode="numeric"></div>
    <div><label for="f-pre">Existing illness?</label><select id="f-pre" data-q="Pre-existing illness"><option>None</option><option>BP / Diabetes</option><option>Other</option><option>Not sure</option></select></div></div>`,
  "life-insurance": `
    <div class="field row2"><div><label for="f-age">Your age</label><input id="f-age" data-q="Age" type="number" min="18" max="70" placeholder="e.g. 32" inputmode="numeric"></div>
    <div><label for="f-inc">Annual income</label><select id="f-inc" data-q="Annual income"><option>Below ₹5 lakh</option><option selected>₹5–10 lakh</option><option>₹10–25 lakh</option><option>Above ₹25 lakh</option></select></div></div>
    <div class="field"><label for="f-smoke">Do you smoke?</label><select id="f-smoke" data-q="Smoker"><option>No</option><option>Yes</option></select></div>`,
  "motor-insurance": `
    <div class="field"><span class="lbl">Vehicle type</span><div class="chips" data-q="Vehicle"><button type="button" class="chip" aria-pressed="true">Car</button><button type="button" class="chip" aria-pressed="false">Two-wheeler</button><button type="button" class="chip" aria-pressed="false">Commercial</button></div></div>
    <div class="field row2"><div><label for="f-reg">Registration no.</label><input id="f-reg" data-q="Registration no." type="text" placeholder="e.g. BR01AB1234"></div>
    <div><label for="f-exp">Policy status</label><select id="f-exp" data-q="Policy status"><option>Expiring soon</option><option>Already expired</option><option>New vehicle</option></select></div></div>`,
  "travel-insurance": `
    <div class="field"><span class="lbl">Trip type</span><div class="chips" data-q="Trip"><button type="button" class="chip" aria-pressed="true">International</button><button type="button" class="chip" aria-pressed="false">Domestic</button><button type="button" class="chip" aria-pressed="false">Student</button></div></div>
    <div class="field row2"><div><label for="f-dest">Destination</label><input id="f-dest" data-q="Destination" type="text" placeholder="e.g. Dubai"></div>
    <div><label for="f-trav">Travellers</label><input id="f-trav" data-q="Travellers" type="number" min="1" max="20" placeholder="e.g. 2" inputmode="numeric"></div></div>`,
};

// ---------- Home ----------
layout({
  file: "index.html",
  title: `${BRAND.name} — The right health insurance, within your budget`,
  desc: "Free, transparent advice on health, life, motor and travel insurance. 50+ insurers, 150+ policies, 100% transparency, plus claim support.",
  body: `
  <section class="hero">
    <div class="wrap hero-grid">
      <div>
        <span class="pill"><b>Free</b> Expert advice · No spam calls</span>
        <h1>Your family's health is <em>our responsibility</em></h1>
        <p class="lead">Which insurance is right for your family, within your budget? We compare 150+ policies from 50+ insurers and give you clear, honest advice. No hidden terms, no surprises.</p>
        <div class="cta-row">${waBtn("Free advice on WhatsApp", "Hello! I need health insurance for my family. Please advise.")}${callBtn()}</div>
        <div class="trust">
          <span>${icon("check", 18, 2.4)}No hidden terms</span>
          <span>${icon("check", 18, 2.4)}Support at claim time</span>
          <span>${icon("check", 18, 2.4)}Advice in English &amp; Hindi</span>
        </div>
      </div>
      <form class="finder" data-wa="Hello! I'm looking for health insurance plans. Please send the best 3 options." aria-label="Plan finder">
        <span class="finder-tag">60 SECONDS</span>
        <h3>Find your right plan</h3>
        <p class="sub">Tell us a little, and we'll send the best 3 options on WhatsApp.</p>
        <div class="field"><span class="lbl">Who needs cover?</span>
          <div class="chips" data-q="Cover for" data-multi="true"><button type="button" class="chip" aria-pressed="true">Self</button><button type="button" class="chip" aria-pressed="false">Spouse</button><button type="button" class="chip" aria-pressed="false">Kids</button><button type="button" class="chip" aria-pressed="false">Parents</button></div></div>
        <div class="field row2">
          <div><label for="h-age">Age of eldest member</label><input id="h-age" data-q="Eldest age" type="number" min="1" max="99" placeholder="e.g. 45" inputmode="numeric"></div>
          <div><label for="h-city">City</label><input id="h-city" data-q="City" type="text" placeholder="e.g. Patna"></div>
        </div>
        <div class="field"><span class="lbl">Cover amount (sum insured)</span>
          <div class="chips" data-q="Sum insured"><button type="button" class="chip" aria-pressed="false">₹5 lakh</button><button type="button" class="chip" aria-pressed="true">₹10 lakh</button><button type="button" class="chip" aria-pressed="false">₹25 lakh</button><button type="button" class="chip" aria-pressed="false">₹1 crore</button></div></div>
        <div class="field"><label for="h-pre">Any existing illness? (BP, diabetes, thyroid…)</label>
          <select id="h-pre" data-q="Pre-existing illness"><option>No</option><option>Yes, BP / diabetes</option><option>Yes, something else</option><option>Not sure / want to discuss</option></select></div>
        <button class="btn btn-wa" type="submit">${WA}Get plans on WhatsApp →</button>
        <p class="fine">No charges · Your details stay private</p>
      </form>
    </div>
    <div class="wrap" style="margin-top:64px">
      <div class="stats reveal">
        <div class="stat"><b>50+</b><span>Insurance companies</span></div>
        <div class="stat"><b>150+</b><span>Policies compared</span></div>
        <div class="stat"><b>100%</b><span>Transparency</span></div>
        <div class="stat"><b>₹0</b><span>Advice fee</span></div>
      </div>
    </div>
  </section>

  <section id="services" style="padding-top:24px">
    <div class="wrap">
      <span class="eyebrow">Our services</span>
      <h2>One advisor for every kind of cover</h2>
      <p class="lead">We start with health, and protect your whole family with life, motor and travel insurance too.</p>
      <div class="grid4">
        ${SERVICES.map((s, i) => `
        <div class="card hov reveal${i === 0 ? " dark" : ""}">
          <div class="ic ${i === 0 ? "t-dark" : s.tone}">${icon(s.icon)}</div>
          <h3>${s.name}</h3>
          <p>${s.summary}</p>
          <ul class="plist">${plansOf(s.slug).map(p => `<li><a href="${p.slug}.html">${p.name}</a></li>`).join("")}</ul>
          <a class="more" href="${s.slug}.html">Explore ${s.short.toLowerCase()} insurance →</a>
        </div>`).join("")}
      </div>
    </div>
  </section>

  <section class="band" id="checklist">
    <div class="wrap check-grid">
      <div class="check-side">
        <span class="eyebrow">Before you buy</span>
        <h2>7 things to check before buying health insurance</h2>
        <p class="lead">Understand these 7 points and you're safe. Ignore them and you'll likely face problems at claim time. Open each one to read it.</p>
        <div class="progress">
          <div class="progress-top"><span>You've read</span><span><span id="readCount">0</span> / ${CHECKLIST.length}</span></div>
          <div class="bar"><i id="readBar"></i></div>
          <p id="readMsg">Confused? We'll help you out.</p>
        </div>
      </div>
      <div class="acc" id="acc">${CHECKLIST.map(([t, s, b], i) => `
        <details><summary><span class="num">${i + 1}</span><span>${t}<small>${s}</small></span><span class="plus">${icon("plus", 20)}</span></summary><div class="body">${b}</div></details>`).join("")}
      </div>
    </div>
  </section>
  ${steps}
  ${claimFeature}
  <section style="padding-top:24px">
    <div class="wrap">
      <span class="eyebrow">Our promise</span>
      <h2>Why ${BRAND.name}?</h2>
      <div class="grid3">
        <div class="pcard reveal"><h3>Transparent</h3><p>No hidden terms, no surprises. We tell you exactly what the policy says, both its strengths and its weak spots.</p></div>
        <div class="pcard reveal"><h3>Within your budget</h3><p>Not the most expensive policy, but the right one, matched to your income and needs.</p></div>
        <div class="pcard reveal"><h3>Always with you</h3><p>One name, one number, even after you buy. For renewals, claims and any question you have.</p></div>
      </div>
    </div>
  </section>
  ${faqBlock([
    ["Do you charge for your advice?", "No. Our advice and comparisons are completely free. You pay only the premium set by the insurer."],
    ["Which insurance companies do you work with?", "We compare plans from 50+ leading insurers across health, life, motor and travel, so you see the full market and not just one company."],
    ["Can my parents (60+) get health insurance?", "Yes. There are dedicated senior citizen plans. We look at their medical history and recommend the plan with the best mix of waiting period, co-pay and cover."],
    ["Will you help when I need to make a claim?", "Yes, and it's what we care about most. We help with documents, cashless approvals, reimbursement and follow-ups with the insurer."],
    ["I already have a policy. Can you review it?", "Absolutely. Send us your policy document on WhatsApp and we'll tell you honestly whether it's good enough or has gaps."],
  ])}
  ${finalCta("Illness never comes with a warning.<br>Prepare before it does.", "A 2-minute conversation, and the right plan for your family arrives on your WhatsApp.", "Hello! I'd like free insurance advice.")}
  `,
});

// ---------- Service pages ----------
for (const s of SERVICES) {
  const plans = plansOf(s.slug);
  layout({
    file: `${s.slug}.html`, active: s.slug,
    title: `${s.name} — ${BRAND.name}`,
    desc: `${s.summary} Free, transparent advice from ${BRAND.name}.`,
    body: `
  <section class="hero page-hero">
    <div class="wrap">
      ${crumbs([["Home", "index.html"], [s.name]])}
      <div class="hero-grid">
        <div>
          <span class="eyebrow">${s.name}</span>
          <h1>${s.title}</h1>
          <p class="lead">${s.lead}</p>
          <div class="cta-row">${waBtn("Get a free quote", `Hello! I'd like a quote for ${s.name.toLowerCase()}.`)}${callBtn()}</div>
          <div class="tags">${s.highlights.map(h => `<span class="tag">${h}</span>`).join("")}</div>
        </div>
        ${enquiryForm(`Get the best ${s.short.toLowerCase()} plans`, "Share a few details and we'll send the best options on WhatsApp.", `Hello! I'd like a quote for ${s.name.toLowerCase()}.`, serviceExtra[s.slug])}
      </div>
    </div>
  </section>

  <section style="padding-top:24px">
    <div class="wrap">
      <span class="eyebrow">Plans we offer</span>
      <h2>${s.name} plans</h2>
      <p class="lead">Each plan type suits a different need. Open one to see who it's for, what it covers and what to check before you buy.</p>
      <div class="${plans.length % 3 === 0 ? "grid3" : plans.length === 4 ? "grid2" : "grid3"}">
        ${plans.map(p => `
        <a class="card plan-card reveal" href="${p.slug}.html">
          <div class="ic ${p.tone}">${icon(p.icon)}</div>
          <div class="tagline">${p.kicker}</div>
          <h3>${p.name}</h3>
          <p>${p.summary}</p>
          <span class="more">View plan details →</span>
        </a>`).join("")}
      </div>
    </div>
  </section>

  <section class="band">
    <div class="wrap">
      <span class="eyebrow">Coverage</span>
      <h2>What's covered, and what isn't</h2>
      <p class="lead">These are typical features. The exact cover depends on the insurer and plan, and we'll walk you through the policy wording before you buy.</p>
      <div class="split">
        <div class="panel"><h3>Usually covered</h3><ul class="ticks">${s.covered.map(c => `<li>${c}</li>`).join("")}</ul></div>
        <div class="panel"><h3>Usually not covered</h3><ul class="ticks x">${s.notCovered.map(c => `<li>${c}</li>`).join("")}</ul></div>
      </div>
    </div>
  </section>

  <section>
    <div class="wrap">
      <span class="eyebrow">Buying guide</span>
      <h2>How to choose the right ${s.short.toLowerCase()} plan</h2>
      <div class="points">${s.choose.map(([h, p]) => `<div class="point reveal"><h4>${h}</h4><p>${p}</p></div>`).join("")}</div>
    </div>
  </section>
  ${steps}
  ${faqBlock(s.faq, `${s.name}: your questions answered`)}
  ${finalCta(`Not sure which ${s.short.toLowerCase()} plan is right?`, "Tell us about your situation, and we'll compare plans from 50+ insurers and recommend the best fit, free of charge.", `Hello! I need help choosing ${s.name.toLowerCase()}.`)}
  `,
  });
}

// ---------- Plan pages ----------
for (const p of PLANS) {
  const s = svc(p.service);
  const siblings = plansOf(s.slug).filter(x => x.slug !== p.slug);
  const msg = `Hello! I'm interested in the ${p.name} (${s.name}). Please share the best options.`;
  layout({
    file: `${p.slug}.html`, active: s.slug,
    title: `${p.name} — ${s.name} | ${BRAND.name}`,
    desc: `${p.summary} Compare ${p.name.toLowerCase()} options from 50+ insurers with free advice.`,
    body: `
  <section class="hero page-hero">
    <div class="wrap">
      ${crumbs([["Home", "index.html"], [s.name, `${s.slug}.html`], [p.name]])}
      <div class="hero-grid">
        <div>
          <span class="eyebrow">${p.kicker}</span>
          <h1>${p.name}</h1>
          <p class="lead">${p.lead}</p>
          <div class="cta-row">${waBtn("Get best options", msg)}${callBtn("Talk to an advisor")}</div>
        </div>
        <div class="hero-art">
          <div class="big-ic ${p.tone}">${icon(p.icon, 34)}</div>
          <h3>Ideal for</h3>
          <ul class="ticks">${p.idealFor.map(i => `<li>${i}</li>`).join("")}</ul>
          <div class="tags"><span class="tag">${s.name}</span><span class="tag">50+ insurers compared</span></div>
        </div>
      </div>
    </div>
  </section>

  <section class="band">
    <div class="wrap">
      <span class="eyebrow">Key features</span>
      <h2>What you get with a ${p.name.toLowerCase()}</h2>
      <div class="grid3">${p.points.map(([h, d]) => `
        <div class="card reveal"><div class="ic ${p.tone}" style="width:44px;height:44px;border-radius:14px">${icon("check", 20, 2.4)}</div><h3 style="font-size:18px">${h}</h3><p>${d}</p></div>`).join("")}
      </div>
    </div>
  </section>

  <section>
    <div class="wrap split" style="margin-top:0;align-items:start">
      <div>
        <span class="eyebrow">Before you buy</span>
        <h2>What to check</h2>
        <p class="lead">Plans can look the same on paper but pay out very differently. These are the details we check for you.</p>
        <ul class="ticks" style="margin-top:24px;font-size:16px">${p.check.map(c => `<li>${c}</li>`).join("")}</ul>
      </div>
      ${enquiryForm(`Get ${p.name.toLowerCase()} quotes`, "We'll compare insurers and send you the best 3 options.", msg, serviceExtra[s.slug])}
    </div>
  </section>

  <section style="padding-top:0">
    <div class="wrap">
      <span class="eyebrow">More ${s.short.toLowerCase()} plans</span>
      <h2>Compare other options</h2>
      <div class="grid3">${siblings.slice(0, 3).map(x => `
        <a class="card plan-card reveal" href="${x.slug}.html"><div class="ic ${x.tone}">${icon(x.icon)}</div><div class="tagline">${x.kicker}</div><h3>${x.name}</h3><p>${x.summary}</p><span class="more">View plan →</span></a>`).join("")}
      </div>
      <p style="margin-top:24px"><a class="more" style="font-weight:600;color:var(--teal)" href="${s.slug}.html">See all ${s.name.toLowerCase()} plans →</a></p>
    </div>
  </section>
  ${finalCta(`Want the best ${p.name.toLowerCase()} for your family?`, "We'll compare plans from 50+ insurers and explain every condition before you decide. It's free.", msg)}
  `,
  });
}

// ---------- Claim assistance ----------
layout({
  file: "claim-assistance.html", active: "claims",
  title: `Claim Assistance — ${BRAND.name}`,
  desc: "Help with cashless approvals, reimbursement claims, documents and follow-ups with the insurer, from your insurance advisor.",
  body: `
  <section class="hero page-hero">
    <div class="wrap">
      ${crumbs([["Home", "index.html"], ["Claim Assistance"]])}
      <div class="hero-grid">
        <div>
          <span class="eyebrow">Claim assistance</span>
          <h1>We stand by you at claim time</h1>
          <p class="lead">A policy is only as good as its claim. When you or a family member is in hospital, or your vehicle is damaged, we handle the paperwork and follow-ups so you can focus on what matters.</p>
          <div class="cta-row">${waBtn("I need claim help now", "Hello! I need help with an insurance claim.")}${callBtn()}</div>
        </div>
        <div class="hero-art">
          <div class="big-ic t-teal">${icon("claim", 34)}</div>
          <h3>What we help with</h3>
          <ul class="ticks"><li>Cashless pre-authorisation at the hospital</li><li>Reimbursement claim filing</li><li>Document checklist and review</li><li>Follow-ups with the insurer or TPA</li><li>Motor claim surveys and garage coordination</li><li>Help with rejected or short-paid claims</li></ul>
        </div>
      </div>
    </div>
  </section>

  <section class="band">
    <div class="wrap">
      <span class="eyebrow">Cashless vs reimbursement</span>
      <h2>Two ways to claim health insurance</h2>
      <div class="tbl-wrap"><table class="tbl">
        <thead><tr><th></th><th>Cashless claim</th><th>Reimbursement claim</th></tr></thead>
        <tbody>
          <tr><td>Where</td><td>Network hospitals only</td><td>Any hospital</td></tr>
          <tr><td>Who pays the hospital</td><td>The insurer pays the hospital directly</td><td>You pay first, then the insurer pays you back</td></tr>
          <tr><td>When to inform</td><td>Usually before a planned admission, or soon after an emergency admission</td><td>Within the time limit in your policy after discharge</td></tr>
          <tr><td>Key documents</td><td>Policy / health card, ID proof, pre-authorisation form</td><td>Claim form, original bills, discharge summary, reports, prescriptions</td></tr>
          <tr><td>How we help</td><td>We coordinate with the TPA desk and follow up on approvals</td><td>We check documents before submission to avoid queries and delays</td></tr>
        </tbody>
      </table></div>
    </div>
  </section>

  <section>
    <div class="wrap">
      <span class="eyebrow">Step by step</span>
      <h2>How a claim works with us</h2>
      <div class="points">
        <div class="point reveal"><h4>Inform us immediately</h4><p>Message us on WhatsApp with the patient's name, hospital and policy number. Don't wait until discharge.</p></div>
        <div class="point reveal"><h4>We notify the insurer</h4><p>We make sure the insurer or TPA is informed within the policy's time limit.</p></div>
        <div class="point reveal"><h4>Documents, sorted</h4><p>We send you a checklist and review your documents so nothing is missing.</p></div>
        <div class="point reveal"><h4>Follow-up until settlement</h4><p>We track the claim and handle any queries from the insurer until it's paid.</p></div>
      </div>
    </div>
  </section>
  ${faqBlock([
    ["Do you help with policies bought elsewhere?", "Our full claim support is for policies bought through us. For other policies, message us and we'll guide you as best we can."],
    ["Why are claims usually rejected?", "Common reasons include undisclosed medical history, claims made during a waiting period, excluded treatments, and missing documents. Good advice before you buy prevents most of these."],
    ["Can a rejected claim be reconsidered?", "Often, yes. You can ask the insurer to review it, and if that fails, escalate to the insurer's grievance cell and then the Insurance Ombudsman. We'll explain your options."],
  ], "Claim questions")}
  ${finalCta("Facing a claim right now?", "Message us. We'll tell you exactly what to do next.", "Hello! I need help with an insurance claim.")}
  `,
});

// ---------- Contact ----------
layout({
  file: "contact.html", active: "contact",
  title: `Contact — ${BRAND.name}`,
  desc: `Get free insurance advice from ${BRAND.name} on WhatsApp or by phone.`,
  body: `
  <section class="hero page-hero">
    <div class="wrap">
      ${crumbs([["Home", "index.html"], ["Contact"]])}
      <div class="contact-grid">
        <div>
          <span class="eyebrow">Contact us</span>
          <h1>Let's find the right cover for you</h1>
          <p class="lead">Free advice, with no pressure and no spam calls. Message us any time and we'll reply as soon as we can.</p>
          <div class="cinfo" style="margin-top:32px">
            <a class="js-wa" href="#" data-msg="Hello! I'd like some advice on insurance."><div class="ic" style="background:#dcf5e6;color:#1faa59">${icon("chat", 22)}</div><div><b>WhatsApp</b><span>Fastest way to reach us</span></div></a>
            <a class="js-call" href="#"><div class="ic t-teal">${icon("phone", 22)}</div><div><b class="js-phone-text">+91 XXXXX XXXXX</b><span>Call us</span></div></a>
            <div class="ci"><div class="ic t-orange">${icon("clock", 22)}</div><div><b>Mon–Sat, 10 am – 7 pm</b><span>Claim emergencies: message any time</span></div></div>
          </div>
        </div>
        <form class="finder" data-wa="Hello! I'd like some advice on insurance." aria-label="Contact form">
          <span class="finder-tag">FREE ADVICE</span>
          <h3>Send us a message</h3>
          <p class="sub">This opens WhatsApp with your message ready to send.</p>
          <div class="field row2">
            <div><label for="c-name">Your name</label><input id="c-name" data-q="Name" type="text" autocomplete="name" placeholder="e.g. Priya Singh"></div>
            <div><label for="c-city">City</label><input id="c-city" data-q="City" type="text" placeholder="e.g. Patna"></div>
          </div>
          <div class="field"><label for="c-type">I'm interested in</label>
            <select id="c-type" data-q="Interested in">${SERVICES.map(s => `<optgroup label="${s.name}">${plansOf(s.slug).map(p => `<option>${p.name}</option>`).join("")}</optgroup>`).join("")}<option>Claim assistance</option><option>Policy review</option></select></div>
          <div class="field"><label for="c-msg">Message</label><textarea id="c-msg" data-q="Message" placeholder="Tell us about your family, budget or question…"></textarea></div>
          <button class="btn btn-wa" type="submit">${WA}Send on WhatsApp</button>
          <p class="fine">No charges · Your details stay private</p>
        </form>
      </div>
    </div>
  </section>
  `,
});


// ---------- Assemble ONE self-contained file ----------
const toRoute = html => html.replace(/href="([a-z0-9-]+)\.html"/g, (_, f) => `href="#/${f === "index" ? "" : f}"`);
const { header, footer } = chrome();
const pageHtml = pages.map(p => {
  let body = p.body;
  // ids repeat across pages (e.g. form fields); make them unique per page
  if (p.id !== "home") body = body.replace(/\b(id|for)="([^"]+)"/g, `$1="${p.id}--$2"`);
  return `<div class="page" data-page="${p.id}" data-nav="${p.active}" data-title="${p.title.replace(/"/g, "&quot;")}" data-desc="${p.desc.replace(/"/g, "&quot;")}"${p.id === "home" ? "" : " hidden"}>${body}</div>`;
}).join("\n");
const css = readFileSync(join(OUT, "assets/style.css"), "utf8");
const js = readFileSync(join(OUT, "assets/site.js"), "utf8");
const router = `
// ---- Page router: every page lives in this one file ----
(function () {
  const pages = [...document.querySelectorAll(".page")];
  const ids = new Set(pages.map(p => p.dataset.page));
  const meta = document.querySelector('meta[name="description"]');
  function show() {
    let id = location.hash.replace(/^#\\/?/, "") || "home";
    if (!ids.has(id)) id = "home";
    let cur;
    pages.forEach(p => { const on = p.dataset.page === id; p.hidden = !on; if (on) cur = p; });
    document.title = cur.dataset.title;
    if (meta) meta.content = cur.dataset.desc;
    document.querySelectorAll("[data-nav]:not(.page)").forEach(a => a.classList.toggle("active", a.dataset.nav === cur.dataset.nav));
    cur.querySelectorAll(".reveal:not(.in)").forEach(el => io.observe(el));
    const m = document.querySelector(".mnav"); if (m && m.classList.contains("open")) document.querySelector(".burger").click();
    window.scrollTo(0, 0);
  }
  addEventListener("hashchange", show);
  show();
})();`;

const html = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${pages[0].title}</title>
<meta name="description" content="${pages[0].desc}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
${css}
.page[hidden]{display:none}
</style>
</head>
<body>
${toRoute(header)}
<main>
${toRoute(pageHtml)}
</main>
${toRoute(footer)}
<script>
${js}
${router}
</script>
</body>
</html>
`;
writeFileSync(join(OUT, "index.html"), html);
console.log(`Built index.html: ${pages.length} pages in one file (${(html.length / 1024).toFixed(0)} KB)`);
