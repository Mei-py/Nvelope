// Compare normalized decimal strings. The server projects and confirms the effect.
function billDate(value) {
  return new Date(value + "T12:00").toLocaleDateString("ru-RU", {
    day: "numeric", month: "long", year: "numeric",
  });
}

function showBillDifference(section, payment, formatMoney) {
  if (!section) return;
  const delta = payment?.difference;
  section.hidden = !delta || /^0(?:\.0+)?$/.test(delta);
  if (section.hidden) return;
  const excess = delta.startsWith("-");
  section.querySelector("[data-difference-title]").textContent =
    (excess ? "Переплата " : "Осталось оплатить ") + formatMoney(delta.replace("-", ""));
  section.querySelector("fieldset").hidden = excess;
  const result = section.querySelector("[data-bill-result]");
  result.textContent = excess ? "Платёж закроется. Переплата не переносится на следующий месяц."
    : payment.decision === "close" ? "Платёж закроется без дополнительного списания."
    : payment.decision === "later" ? "Срок оплаты останется прежним · " + billDate(payment.date) : "";
}

function setupBillPayments(form, changed, formatMoney, requested) {
  const section = form.querySelector("[data-bill-binding]");
  const find = selector => section.querySelector(selector);
  const picker = document.getElementById("expense-bill-picker");
  const search = picker.querySelector("input");
  const options = picker.querySelector("[data-bill-options]");
  const amount = form.elements.amount;
  let bills = [];
  let candidates = [];
  let pinned;
  let envelopeId;
  let selected;
  let excluded;
  let today;

  function clearDecision() {
    for (const radio of section.querySelectorAll("input")) radio.checked = false;
  }

  function describe(bill) {
    return "До " + billDate(bill.date) + (/^0(?:\.0+)?$/.test(bill.paid) ? ""
      : " · оплачено " + formatMoney(bill.paid));
  }

  function render(envelope, field) {
    if (envelopeId !== envelope?.id) {
      pinned = null;
      excluded = false;
      envelopeId = envelope?.id;
    }
    candidates = bills.filter(b => b.envelope_id === envelopeId);
    section.hidden = !candidates.length;
    const raw = amount.value.replace(/\s/g,"").replace(",", ".");
    const [whole, fraction = ""] = raw.split(".");
    const value = whole.replace(/^0+(?=\d)/, "") + "." + fraction.padEnd(2, "0");
    // Future months opened elsewhere stay available for explicit selection only.
    const matches = candidates.filter(b =>
      b.date.slice(0, 7) <= today.slice(0, 7) && b.outstanding === value
    );
    const bill = pinned ? candidates.find(b => b.id === pinned)
      : !excluded && matches.length === 1 ? matches[0] : null;
    if (field === amount || selected !== bill) {
      clearDecision();
      find("[data-bill-difference]").hidden = true;
    }
    selected = bill;
    find("[data-bill-selected]").hidden = !bill;
    find("[data-bill-choose]").hidden = Boolean(bill);
    find("[data-match]").textContent = bill ? (pinned ? "Выбран" : "Подсказка по сумме") : "Не выбран";
    picker.querySelector("[data-bill-envelope]").textContent = envelope?.name || "";
    if (bill) {
      find("[data-bill-name]").textContent = bill.name;
      find("[data-bill-due]").textContent = describe(bill);
      find("[data-bill-sum]").textContent = formatMoney(bill.outstanding);
    }
  }

  function filter() {
    const query = search.value.trim().toLocaleLowerCase("ru");
    options.replaceChildren();
    for (const bill of candidates) {
      if (!bill.name.toLocaleLowerCase("ru").includes(query)) continue;
      const button = document.createElement("button");
      button.type = "button";
      const name = document.createElement("span");
      name.textContent = bill.name;
      const due = document.createElement("small");
      due.textContent = describe(bill);
      name.append(due);
      const remaining = document.createElement("b");
      remaining.textContent = formatMoney(bill.outstanding);
      button.classList.toggle("late", bill.date < today);
      button.append(name, remaining);
      button.addEventListener("click", () => {
        pinned = bill.id;
        excluded = false;
        picker.close();
        changed(button);
        find("[data-bill-change]").focus();
      });
      options.append(button);
    }
    picker.querySelector("[data-bill-empty]").hidden = Boolean(options.childElementCount);
  }
  search.addEventListener("input", filter);
  search.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.isComposing) {
      event.preventDefault();
      options.firstChild?.click();
    }
  });
  for (const button of section.querySelectorAll("[data-bill-change],[data-bill-choose]")) {
    button.addEventListener("click", () => {
      search.value = "";
      filter();
      picker.showModal();
      search.focus();
    });
  }
  find("[data-bill-remove]").addEventListener("click", event => {
    excluded = true;
    pinned = null;
    changed(event.target);
    find("[data-bill-choose]").focus();
  });
  return {
    render,
    populate(data, envelope, reset, initial) {
      bills = data.bills || [];
      today = data.effective_date;
      if (!reset) return;
      envelopeId = envelope?.id;
      excluded = false;
      pinned = initial ? requested : null;
      requested = null;
      const bill = bills.find(b => b.id === pinned && b.envelope_id === envelopeId);
      if (bill) amount.value = bill.outstanding.replace(/\.00$/, "").replace(".", ",");
      else pinned = null;
    },
    payload(body) {
      if (selected) body.set("occurrence_id", selected.id);
      else body.delete("remainder");
    },
    project(payment) {
      showBillDifference(find("[data-bill-difference]"), payment, formatMoney);
    },
  };
}
