function setupDisclosure(toggle, panel) {
  const dialog = toggle.closest("dialog");
  let animations = [];

  function stop() {
    for (const animation of animations) animation.cancel();
    animations = [];
  }

  function setOpen(open, animate = false) {
    toggle.setAttribute("aria-expanded", String(open));
    panel.inert = !open;
    if (!animate || matchMedia("(prefers-reduced-motion: reduce)").matches) {
      stop();
      panel.hidden = !open;
      dialog?.style.removeProperty("--settings-top");
      return;
    }
    if (animations.length) {
      for (const animation of animations) animation.reverse();
      return;
    }

    // Keep the title still while the panel grows. Short screens scroll inside the form.
    if (dialog && !dialog.style.getPropertyValue("--settings-top")) {
      const top = dialog.getBoundingClientRect().top;
      dialog.style.setProperty("--settings-top", "min(" + top + "px, 40dvh)");
    }
    panel.hidden = false;
    const parent = panel.parentElement;
    const layout = getComputedStyle(parent);
    const gap = parseFloat(layout.rowGap) || 0;
    const grid = layout.display === "grid";
    const height = panel.getBoundingClientRect().height;
    const timing = {duration: 280, easing: "ease", direction: open ? "normal" : "reverse", fill: "both"};
    // Grid rows stop at zero. Take the gap from the preceding full-width
    // toggle in the editor, or from the form margin for page filters.
    if (grid && gap) {
      const spacer = dialog ? toggle : parent;
      const margin = parseFloat(getComputedStyle(spacer).marginBottom);
      animations.push(spacer.animate([
        {marginBottom: (margin - gap) + "px"}, {marginBottom: margin + "px"},
      ], timing));
    }
    // Clipping alone leaves the full fields in the modal's scrollable area.
    // Animate the actual box so it never extends past the moving footer.
    const frames = dialog ? [
      {height: "0px", marginBottom: (grid ? 0 : -gap) + "px", overflow: "clip", opacity: 0},
      {height: height + "px", marginBottom: "0px", overflow: "clip", opacity: 1},
    ] : [
      {marginBottom: -height + "px", clipPath: "inset(0 0 100%)", opacity: 0},
      {marginBottom: "0px", clipPath: "inset(0)", opacity: 1},
    ];
    const slide = panel.animate(frames, timing);
    animations.push(slide);
    slide.onfinish = () => {
      panel.hidden = panel.inert;
      stop();
    };
  }

  toggle.addEventListener("click", () => {
    setOpen(toggle.getAttribute("aria-expanded") !== "true", true);
  });
  return setOpen;
}
