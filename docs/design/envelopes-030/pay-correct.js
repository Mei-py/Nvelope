// Fixed examples for review. Actual projections belong to the posting service.
window.openCorrection = function openCorrection(view) {
  if (document.getElementById("bill-review")) return;
  const deleting = view === "delete";
  const dialog = document.createElement("dialog");
  dialog.className = "modal";
  dialog.id = "bill-review";
  dialog.setAttribute("aria-labelledby","bill-review-heading");
  dialog.innerHTML = `
    <form method="dialog">
      <div class="modal-header">
        <h2 id="bill-review-heading" tabindex="-1">${deleting ? "Удалить операцию?" : "Подтвердите изменения"}</h2>
        <button type="button" class="modal-close" aria-label="Закрыть">×</button>
      </div>
      <div class="modal-body">
        <section class="bill-reference">
          <h3>Интернет · 10 марта 2027</h3>
          <p>ЖКХ · Основная карта</p>
        </section>
        ${deleting ? `
          <p>Удалить расход на 800 ₽? Отменить удаление нельзя.</p>
        ` : `
          <fieldset>
            <legend>Сумма расхода уменьшится до 600 ₽. Что делать с остатком 200 ₽?</legend>
            <label class="choice"><input type="radio" name="remainder" value="open" required>
              <span>Доплачу позже<small>Останется оплатить 200 ₽ за март.</small></span>
            </label>
            <label class="choice"><input type="radio" name="remainder" value="close" required>
              <span>Закрыть платёж<small>За март достаточно 600 ₽.</small></span>
            </label>
          </fieldset>`}
        <section class="transfer-preview" aria-live="polite">
          <h3>${deleting ? "После удаления" : "После изменения"}</h3>
          <table>
            <thead><tr><th scope="col">Показатель</th><th scope="col">Сейчас</th><th scope="col">Будет</th></tr></thead>
            <tbody>
              <tr><th scope="row">Расход</th><td>800 ₽</td><td>${deleting ? "0 ₽" : "600 ₽"}</td></tr>
              <tr><th scope="row">Основная карта</th><td>49 200 ₽</td><td>${deleting ? "50 000 ₽" : "49 400 ₽"}</td></tr>
              <tr><th scope="row">Конверт «ЖКХ»</th><td>3 700 ₽</td><td>${deleting ? "4 500 ₽" : "3 900 ₽"}</td></tr>
              <tr><th scope="row">К оплате за март</th><td>0 ₽</td><td data-left>${deleting ? "800 ₽" : "—"}</td></tr>
            </tbody>
          </table>
        </section>
        <p class="bill-result">${deleting ? "Мартовский платёж снова станет неоплаченным. " : ""}Сумма на апрель останется прежней.</p>
      </div>
      <div class="modal-footer">
        <button type="button" class="btn btn-secondary">Отмена</button>
        <button type="submit" class="btn${deleting ? " btn-delete" : ""}" ${deleting ? "" : "disabled"}>${deleting ? "Удалить" : "Подтвердить"}</button>
      </div>
    </form>`;
  const form = dialog.querySelector("form");
  form.onchange = event => {
    dialog.querySelector("[data-left]").textContent = event.target.value === "open" ? "200 ₽" : "0 ₽";
    dialog.querySelector("[type=submit]").disabled = false;
  };
  dialog.querySelectorAll("[type=button]").forEach(button => button.onclick = () => dialog.close());
  dialog.onclose = () => dialog.remove();
  document.body.append(dialog);
  dialog.showModal();
  dialog.querySelector("h2").focus();
};
