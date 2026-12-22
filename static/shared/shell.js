const more = document.querySelector(".more");
const secondary = document.querySelector("#secondary");
function closeMenu() {
  more.setAttribute("aria-expanded", "false");
}
more.addEventListener("click", () => {
  const opening = more.getAttribute("aria-expanded") === "false";
  more.setAttribute("aria-expanded", String(opening));
});
function dismissOutside(event) {
  if (!more.contains(event.target) && !secondary.contains(event.target)) closeMenu();
}
document.addEventListener("click", dismissOutside);
document.addEventListener("focusin", dismissOutside);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && more.getAttribute("aria-expanded") === "true") {
    closeMenu();
    more.focus();
  }
});
matchMedia("(max-width: 1139px)").addEventListener("change", (event) => {
  if (!event.matches) closeMenu();
});

const themes = document.querySelector(".themes");
if (themes) {
  themes.hidden = false;
  const choices = themes.querySelectorAll("button");
  for (const button of choices) {
    button.addEventListener("click", () => {
      document.documentElement.dataset.theme = button.dataset.choice;
      for (const item of choices) item.setAttribute("aria-pressed", String(item === button));
    });
  }
}

const month = document.querySelector(".month");
if (month) {
  month.hidden = false;
  const current = new Date();
  current.setDate(1);
  const names = new Intl.DateTimeFormat("ru", { month: "long" });
  function showMonth(offset) {
    current.setMonth(current.getMonth() + offset);
    const name = names.format(current);
    month.querySelector("output").value = name[0].toUpperCase() + name.slice(1) + " " + current.getFullYear();
  }
  const [previous, next] = month.querySelectorAll("button");
  previous.addEventListener("click", () => showMonth(-1));
  next.addEventListener("click", () => showMonth(1));
  showMonth(0);
}
