// Start drawings when they come into view, and pause loops when they leave it.
const items = document.querySelectorAll("[data-play]");
if ("IntersectionObserver" in window) {
  const seen = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (e.isIntersecting) e.target.classList.add("play");
      e.target.classList.toggle("away", !e.isIntersecting);
    }
  }, { threshold: 0.2 });
  items.forEach((el) => seen.observe(el));
} else {
  items.forEach((el) => el.classList.add("play"));
}

// Switching language keeps your place on the page. Nothing is stored after the switch.
const KEY = "lang-switch";
document.querySelectorAll(".toggle a").forEach((a) => a.addEventListener("click", () => {
  const room = document.documentElement.scrollHeight - innerHeight;
  sessionStorage.setItem(KEY, room > 0 ? scrollY / room : 0);
}));
const saved = sessionStorage.getItem(KEY);
if (saved !== null) {
  sessionStorage.removeItem(KEY);
  const room = document.documentElement.scrollHeight - innerHeight;
  scrollTo({ top: saved * room, behavior: "instant" });
}
