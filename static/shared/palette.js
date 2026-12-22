(() => {
  const observer = new ResizeObserver(entries => {
    for (const { target: grid } of entries) {
      const selected = grid.querySelector("input:checked");
      if (!selected || !grid.clientHeight || grid.scrollHeight <= grid.clientHeight) continue;
      const offset = selected.getBoundingClientRect().top - grid.getBoundingClientRect().top;
      grid.scrollTop += offset - (grid.clientHeight - selected.offsetHeight) / 2;
    }
  });
  const observe = () => document.querySelectorAll(".palette").forEach(grid => observer.observe(grid));
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", observe);
  else observe();
})();
