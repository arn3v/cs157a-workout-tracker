document.addEventListener("DOMContentLoaded", function () {
  const container = document.getElementById("set-rows-container");
  const addButton = document.getElementById("add-set-row-btn");
  const template = document.getElementById("set-row-template");

  if (!container || !addButton || !template) {
    return;
  }

  const countEl = document.getElementById("summary-set-count");
  const countLabelEl = document.getElementById("summary-set-label");
  const volumeEl = document.getElementById("summary-volume");
  const numberFormat = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });

  function rowVolume(row) {
    const weight = parseFloat(row.querySelector("input[name='weight[]']").value);
    const reps = parseInt(row.querySelector("input[name='reps[]']").value, 10);
    if (isNaN(weight) || isNaN(reps) || weight < 0 || reps < 1) {
      return null;
    }
    return weight * reps;
  }

  function updateSummary() {
    const rows = container.querySelectorAll(".set-row");
    let total = 0;
    rows.forEach(function (row) {
      const vol = rowVolume(row);
      const volEl = row.querySelector(".set-row-volume");
      if (volEl) {
        volEl.textContent = vol === null ? "–" : numberFormat.format(vol);
      }
      if (vol !== null) {
        total += vol;
      }
    });
    if (countEl) countEl.textContent = rows.length;
    if (countLabelEl) countLabelEl.textContent = rows.length === 1 ? "set" : "sets";
    if (volumeEl) volumeEl.textContent = numberFormat.format(total);
  }

  function updateRowLabels() {
    const rows = container.querySelectorAll(".set-row");
    rows.forEach(function (row, idx) {
      const badge = row.querySelector(".set-row-index");
      if (badge) {
        badge.textContent = idx + 1;
      }
      const removeBtn = row.querySelector(".remove-set-row-btn");
      if (removeBtn) {
        removeBtn.disabled = rows.length === 1;
        removeBtn.setAttribute("aria-label", "Remove set " + (idx + 1));
      }
    });
    updateSummary();
  }

  addButton.addEventListener("click", function () {
    const clone = template.content.cloneNode(true);
    const existingRows = container.querySelectorAll(".set-row");
    if (existingRows.length > 0) {
      const lastRow = existingRows[existingRows.length - 1];
      const lastEx = lastRow.querySelector("select[name='exercise_id[]']");
      const lastWeight = lastRow.querySelector("input[name='weight[]']");
      const lastReps = lastRow.querySelector("input[name='reps[]']");
      const newEx = clone.querySelector("select[name='exercise_id[]']");
      const newWeight = clone.querySelector("input[name='weight[]']");
      const newReps = clone.querySelector("input[name='reps[]']");
      if (lastEx && newEx) newEx.value = lastEx.value;
      if (lastWeight && newWeight) newWeight.value = lastWeight.value;
      if (lastReps && newReps) newReps.value = lastReps.value;
    }
    container.appendChild(clone);
    updateRowLabels();
    const rows = container.querySelectorAll(".set-row");
    const newest = rows[rows.length - 1];
    newest.classList.add("is-new");
    const focusTarget = newest.querySelector("select[name='exercise_id[]']");
    if (focusTarget) {
      focusTarget.focus();
    }
  });

  container.addEventListener("click", function (event) {
    const btn = event.target.closest(".remove-set-row-btn");
    if (!btn) return;
    const rows = container.querySelectorAll(".set-row");
    if (rows.length <= 1) return;
    const row = btn.closest(".set-row");
    if (row) {
      const next = row.nextElementSibling || row.previousElementSibling;
      row.remove();
      updateRowLabels();
      const nextBtn = next && next.querySelector(".remove-set-row-btn");
      if (nextBtn && !nextBtn.disabled) {
        nextBtn.focus();
      } else {
        addButton.focus();
      }
    }
  });

  container.addEventListener("input", updateSummary);
  container.addEventListener("change", updateSummary);

  updateRowLabels();
});
