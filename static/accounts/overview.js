(() => {
  const groups = document.querySelectorAll(".group");

  function expand(button, expanded) {
    const grid = document.getElementById(button.getAttribute("aria-controls"));
    grid.hidden = !expanded;
    button.setAttribute("aria-expanded", String(expanded));
  }

  for (const button of groups) {
    button.disabled = false;
    button.addEventListener("click", () => {
      expand(button, button.getAttribute("aria-expanded") !== "true");
    });
  }

  // Keep the server-formatted strings in this page only.
  function amountDisplay(element) {
    const original = element.textContent;
    return (hidden) => {
      element.textContent = hidden ? "••••" : original;
    };
  }

  function eyeDisplay(button) {
    const hideLabel = button.getAttribute("aria-label");
    const icon = button.querySelector("use");
    return (hidden) => {
      button.setAttribute("aria-label", hidden ? button.dataset.show : hideLabel);
      icon.setAttribute("href", hidden ? "#balance-eye-off" : "#balance-eye");
    };
  }

  const globalEye = document.querySelector(".heading .eye");
  const updateEye = eyeDisplay(globalEye);
  const totals = Array.from(document.querySelectorAll(".metric b, .group b"), amountDisplay);
  let hideAll = false;

  const cards = Array.from(document.querySelectorAll(".balance"), (balance) => {
    const button = balance.querySelector("button");
    const updateIcon = eyeDisplay(button);
    const updateAmount = amountDisplay(balance.querySelector("span"));
    let hideCard = false;

    function render() {
      button.disabled = hideAll;
      updateIcon(hideAll || hideCard);
      updateAmount(hideAll || hideCard);
    }

    button.disabled = false;
    button.addEventListener("click", () => {
      hideCard = !hideCard;
      render();
    });
    return { render, reset() { hideCard = false; } };
  });

  function renderOverview() {
    updateEye(hideAll);
    for (const update of totals) update(hideAll);
    for (const card of cards) card.render();
  }

  globalEye.disabled = false;
  globalEye.addEventListener("click", () => {
    hideAll = !hideAll;
    renderOverview();
  });

  window.addEventListener("pageshow", (event) => {
    if (!event.persisted) return;
    for (const button of groups) expand(button, true);
    hideAll = false;
    for (const card of cards) card.reset();
    renderOverview();
  });
})();
