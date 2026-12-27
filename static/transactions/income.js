(() => {
  const income = setupMovementForm("income");
  document.querySelector("#income-dialog [data-without-source]").addEventListener("click", income.clearChoice);
  document.addEventListener("income:missing", ({ detail }) => income.openMissing(detail));
})();
