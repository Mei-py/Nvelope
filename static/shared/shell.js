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
  const error = document.querySelector("#theme-error");
  const root = document.documentElement;
  let saved = root.dataset.theme;
  let saving = false;
  let destination = null;

  function applyTheme(theme) {
    root.dataset.theme = theme;
    for (const item of choices) item.setAttribute("aria-pressed", String(item.dataset.choice === theme));
  }

  async function saveTheme() {
    saving = true;
    error.textContent = "";
    try {
      // Recheck the latest choice after each response so writes never race.
      while (saved !== root.dataset.theme) {
        const theme = root.dataset.theme;
        const body = new FormData(themes);
        body.set("theme", theme);
        const response = await fetch(themes.action, {
          method: "POST",
          body,
          redirect: "error",
          signal: AbortSignal.timeout(10000),
        });
        if (response.status !== 204) throw new Error("Theme save failed");
        saved = theme;
      }
      if (destination) location.assign(destination);
    } catch {
      applyTheme(saved);
      error.textContent = "Не удалось сохранить тему. Попробуйте ещё раз.";
    } finally {
      saving = false;
      destination = null;
    }
  }

  for (const button of choices) {
    button.addEventListener("click", () => {
      applyTheme(button.dataset.choice);
      if (!saving) saveTheme();
    });
  }

  // Wait for the write before requesting the next server-rendered page.
  document.querySelector("form.month")?.addEventListener("submit", event => {
    if (!saving || !event.submitter) return;
    event.preventDefault();
    destination = "?" + new URLSearchParams(new FormData(event.target, event.submitter));
  });

  document.addEventListener("click", (event) => {
    if (!saving || event.defaultPrevented || event.button !== 0 ||
        event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    const link = event.target.closest("a[href]");
    if (!link || link.target || link.hash || link.origin !== location.origin) return;
    event.preventDefault();
    destination = link.href;
  });
}

document.querySelector("[data-allocate]")?.addEventListener("click", event => {
  location.assign(event.currentTarget.dataset.allocate);
});
