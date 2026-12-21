// The header stays at the top; once the page is scrolled it becomes slimmer, with a line below it.
const header = document.querySelector(".top");
const slim = () => header.classList.toggle("scrolled", scrollY > 8);
addEventListener("scroll", slim, { passive: true });
slim();

// With a mouse, an animation in a list of papers stays still and plays only while the
// pointer is over its entry (or a link in it has keyboard focus). On touch screens,
// which show one entry at a time, it plays when it comes into view, like other drawings.
const MOUSE = matchMedia("(hover: hover) and (pointer: fine)").matches;
const LIST = MOUSE ? ".works li, .pubs li" : null;
if (LIST) document.querySelectorAll(LIST).forEach((li) => {
  const anim = li.querySelector(".anim[data-play]");
  if (!anim) return;
  const on = () => anim.classList.add("play"), off = () => anim.classList.remove("play");
  li.addEventListener("pointerenter", on);
  li.addEventListener("pointerleave", off);
  li.addEventListener("focusin", on);
  li.addEventListener("focusout", (e) => { if (!li.contains(e.relatedTarget)) off(); });
});

// Other drawings start when they come into view, and loops pause when they leave it.
const items = [...document.querySelectorAll("[data-play]")].filter((el) => !LIST || !el.closest(LIST));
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
