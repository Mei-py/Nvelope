(() => {
  function initialize(picker) {
    const input = picker.querySelector("input");
    const trigger = picker.querySelector(".icon-trigger");
    const dialog = picker.querySelector("dialog");
    const apply = dialog.querySelector(".icon-apply");
    const list = dialog.querySelector(".icon-list");
    const sections = [...list.children];
    const groups = dialog.querySelectorAll(".icon-groups button");
    const select = dialog.querySelector("select");
    const choices = [...list.querySelectorAll(".icon-choice")];
    let pending;
    let active;

    function highlight(choice) {
      pending?.setAttribute("aria-pressed", "false");
      pending = choice;
      pending?.setAttribute("aria-pressed", "true");
      apply.disabled = !pending;
    }

    function preview(value) {
      input.value = value;
      trigger.value = value;
      const icon = choices.find(button => button.dataset.icon === value);
      trigger.querySelector("path").setAttribute("d", icon?.querySelector("path").getAttribute("d") || "");
      trigger.querySelector("span").textContent = icon?.title || "Выбрать иконку";
    }

    function setActive(choice) {
      if (active) active.tabIndex = -1;
      active = choice;
      active.tabIndex = 0;
    }

    function markGroup(index) {
      select.selectedIndex = index;
      groups.forEach((button, i) => button.setAttribute("aria-current", String(i === index)));
      groups[index].scrollIntoView({ block: "nearest" });
    }

    function jump(index) {
      const section = sections[index];
      list.scrollTop = section.offsetTop;
      setActive(section.querySelector("button"));
      markGroup(index);
    }

    list.addEventListener("scroll", () => {
      if (!dialog.open) return;
      const bottom = list.scrollTop + list.clientHeight >= list.scrollHeight - 1;
      const index = bottom ? sections.length - 1 :
        sections.findLastIndex(section => section.offsetTop <= list.scrollTop + 1);
      if (index >= 0 && index !== select.selectedIndex) markGroup(index);
    });
    groups.forEach((button, i) => button.addEventListener("click", () => jump(i)));
    select.addEventListener("change", () => jump(select.selectedIndex));
    trigger.addEventListener("click", () => {
      highlight(choices.find(button => button.dataset.icon === input.value));
      // Let the dialog restore focus synchronously, before the next field is selected.
      trigger.focus({ preventScroll: true });
      dialog.showModal();
      const choice = pending || choices[0];
      jump(sections.indexOf(choice.closest("section")));
      setActive(choice);
      choice.focus({ preventScroll: true });
      if (pending) choice.scrollIntoView({ block: "nearest" });
    });
    list.addEventListener("click", event => {
      const choice = event.target.closest(".icon-choice");
      if (!choice) return;
      setActive(choice);
      highlight(choice);
    });
    list.addEventListener("keydown", event => {
      const index = choices.indexOf(event.target);
      if (index < 0 || !event.key.startsWith("Arrow")) return;
      event.preventDefault();
      const columns = getComputedStyle(active.parentElement).gridTemplateColumns.split(" ").length;
      const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -columns, ArrowDown: columns };
      const next = choices[index + step[event.key]];
      if (next) {
        setActive(next);
        next.focus();
      }
    });
    dialog.addEventListener("click", event => {
      if (event.target === dialog || event.target.closest(".icon-cancel")) dialog.close();
    });
    apply.addEventListener("click", () => {
      preview(pending.dataset.icon);
      dialog.close();
      input.dispatchEvent(new Event("change", { bubbles: true }));
    });
    input.addEventListener("change", () => preview(input.value));
    input.form?.addEventListener("reset", () => preview(trigger.dataset.initialValue));
  }

  const init = () => document.querySelectorAll(".icon-picker").forEach(initialize);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
