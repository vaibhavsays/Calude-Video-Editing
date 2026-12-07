// ==== Set the client's number here (country code + number, digits only) ====
const PHONE = "91XXXXXXXXXX";

const waLink = msg => `https://wa.me/${PHONE}?text=${encodeURIComponent(msg)}`;
document.querySelectorAll(".js-wa").forEach(a => {
  a.href = waLink(a.dataset.msg || "Hello! I'd like some advice on insurance.");
  a.target = "_blank"; a.rel = "noopener";
});
document.querySelectorAll(".js-call").forEach(a => a.href = `tel:+${PHONE}`);
if (!/X/.test(PHONE)) document.querySelectorAll(".js-phone-text").forEach(el =>
  el.textContent = `+${PHONE.slice(0, 2)} ${PHONE.slice(2, 7)} ${PHONE.slice(7)}`);
document.querySelectorAll(".js-yr").forEach(el => el.textContent = new Date().getFullYear());

// Header border on scroll + mobile menu
const hdr = document.querySelector("header");
addEventListener("scroll", () => hdr.classList.toggle("scrolled", scrollY > 8), { passive: true });
const burger = document.querySelector(".burger"), mnav = document.querySelector(".mnav");
if (burger) burger.addEventListener("click", () => {
  const open = mnav.classList.toggle("open");
  burger.setAttribute("aria-expanded", open);
  document.body.style.overflow = open ? "hidden" : "";
});

// Chip groups
document.querySelectorAll(".chips").forEach(g => {
  const multi = g.dataset.multi === "true";
  g.addEventListener("click", e => {
    const c = e.target.closest(".chip"); if (!c) return;
    if (multi) c.setAttribute("aria-pressed", c.getAttribute("aria-pressed") !== "true");
    else g.querySelectorAll(".chip").forEach(x => x.setAttribute("aria-pressed", x === c));
  });
});

// Any form with data-wa sends its fields to WhatsApp
document.querySelectorAll("form[data-wa]").forEach(f => f.addEventListener("submit", e => {
  e.preventDefault();
  const lines = [];
  f.querySelectorAll("[data-q]").forEach(el => {
    let v;
    if (el.classList.contains("chips")) v = [...el.querySelectorAll('[aria-pressed="true"]')].map(x => x.textContent).join(", ");
    else v = el.value.trim();
    if (v) lines.push(`• ${el.dataset.q}: ${v}`);
  });
  const msg = `${f.dataset.wa}\n\n${lines.join("\n")}`.trim();
  window.open(waLink(msg), "_blank", "noopener");
}));

// Checklist progress
const acc = document.querySelectorAll("#acc details");
if (acc.length) {
  const seen = new Set(), n = acc.length,
    msgs = ["Confused? We'll help you out.", "Good start! Keep going.", "More than halfway there.", "Great — you now know what most buyers miss."];
  acc.forEach((d, i) => d.addEventListener("toggle", () => {
    if (!d.open) return; seen.add(i);
    document.getElementById("readCount").textContent = seen.size;
    document.getElementById("readBar").style.width = (seen.size / n * 100) + "%";
    document.getElementById("readMsg").textContent = msgs[seen.size === n ? 3 : seen.size >= n / 2 ? 2 : 1];
  }));
}

// Reveal on scroll
const io = new IntersectionObserver(es => es.forEach(x => {
  if (x.isIntersecting) { x.target.classList.add("in"); io.unobserve(x.target); }
}), { threshold: .12 });
document.querySelectorAll(".reveal").forEach(el => io.observe(el));
