// D399. Older links should land on the corresponding current workflow.
const currentScenario = new Map([
  ["include", "create"], ["edit", "create"], ["exclude", "create"], ["covered", "create"],
  ["warn", "inside"], ["outside", "inside"], ["back", "inside"], ["excluded", "income"]
]);

// The old screen captures contain obsolete account settings, badges or totals.
// Each example is independent. Values are in whole RUB.
const accountExamples = new Map([
  ["create", [
    ["Карта", 10000, 10000], ["Новый вклад", 0, 15000],
    ["Средства в бюджете", 10000, 25000], ["Не распределено", 10000, 25000]
  ]],
  ["open", [
    ["Карта", 10000, 10000], ["Вклад", 40000, 15000], ["Средства в бюджете", 50000, 25000],
    ["Конверт «Отпуск»", 30000, 30000], ["Не распределено", 20000, 0], ["Не хватает", 0, 5000]
  ]],
  ["delete", [
    ["Карта", 10000, 10000], ["Вклад", 40000, null], ["Средства в бюджете", 50000, 10000],
    ["Конверт «Отпуск»", 30000, 30000], ["Не распределено", 20000, 0], ["Не хватает", 0, 20000]
  ]],
  ["revise", [
    ["Карта", 65000, 62000], ["Вклад", 20000, 23000],
    ["Средства в бюджете", 85000, 85000], ["Не распределено", 10000, 10000]
  ]],
  ["reverse", [
    ["Карта", 65000, 70000], ["Вклад", 20000, 15000],
    ["Средства в бюджете", 85000, 85000], ["Не распределено", 10000, 10000]
  ]],
  ["move", [
    ["Карта", 85000, 70000], ["Вклад", 15000, 30000],
    ["Средства в бюджете", 100000, 100000], ["Не распределено", 25000, 25000]
  ]],
  ["surplus", [
    ["Карта", 70000, 71000], ["Вклад", 15000, 15000],
    ["Средства в бюджете", 85000, 86000], ["Не распределено", 10000, 11000]
  ]],
  ["reconcile", [
    ["Средства в бюджете", 85000, 84500], ["Не распределено", 200, 0],
    ["Осталось покрыть", 0, 300]
  ]],
  ["ready", [
    ["Средства в бюджете", 85000, 84500], ["Не распределено", 200, 0],
    ["Продукты", 2000, 1800], ["Такси", 1000, 900], ["Осталось покрыть", 0, 0]
  ]]
]);

function showAccountExample(key) {
  const example = document.getElementById("account-example");
  const rows = accountExamples.get(key);
  example.hidden = !rows;
  if (!rows) return false;
  const table = document.createElement("table");
  table.createCaption().textContent = "Пример расчёта · Все свои счета входят в бюджет";
  const heading = table.createTHead().insertRow();
  for (const text of ["Показатель", "Сейчас", "После"]) {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = text;
    heading.append(cell);
  }
  const body = table.createTBody();
  for (const [label, before, after] of rows) {
    const row = body.insertRow();
    const name = document.createElement("th");
    name.scope = "row";
    name.textContent = label;
    row.append(name);
    for (const amount of [before, after]) {
      row.insertCell().textContent = amount === null ? "—" : amount.toLocaleString("ru-RU") + " ₽";
    }
  }
  example.replaceChildren(table);
  return true;
}
