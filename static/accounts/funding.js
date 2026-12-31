// Display only the server projection. The same figures are rechecked on confirmation.
function showAccountFunding(root, funding) {
  const panel = root.querySelector("[data-funding]");
  for (const phase of ["before", "after"]) {
    for (const field of ["cash", "assigned", "free", "gap"]) {
      const target = panel.querySelector(`[data-${phase}-${field}]`);
      if (target) target.textContent = funding?.[phase]?.[field] ?? "—";
    }
  }
  const warning = root.querySelector("[data-gap-warning]");
  if (warning) {
    warning.hidden = !funding?.has_gap || (root.hasAttribute("data-action") && root.dataset.action !== "delete");
    warning.querySelector("[data-gap-amount]").textContent = funding?.after.gap ?? "";
  }
  const gap = panel.querySelector("[data-gap-row]");
  gap.hidden = !funding || !(funding.has_gap || funding.before.gap !== funding.after.gap);
  if (panel.matches(".account-projection")) {
    panel.hidden = !funding || (panel.hasAttribute("data-create-only") &&
      funding.before.cash === funding.after.cash);
  }
}
