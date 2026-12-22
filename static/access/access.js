const reveal = document.querySelector(".reveal");
if (reveal) {
  const password = document.getElementById(reveal.getAttribute("aria-controls"));
  reveal.hidden = false;
  reveal.addEventListener("click", () => {
    const show = password.type === "password";
    password.type = show ? "text" : "password";
    reveal.setAttribute("aria-label", show ? "Скрыть пароль" : "Показать пароль");
  });
}

for (const form of document.forms) {
  const submit = form.querySelector('button[type="submit"]');
  if (!submit) continue;
  form.addEventListener("submit", () => { submit.disabled = true; });
  window.addEventListener("pageshow", () => { submit.disabled = false; });
}

if (document.querySelector(".errorlist")) {
  const invalid = document.querySelector('[aria-invalid="true"]');
  (invalid ?? document.querySelector('form input[type="password"]'))?.focus();
}
