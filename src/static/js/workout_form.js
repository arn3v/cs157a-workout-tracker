document.addEventListener("DOMContentLoaded", function () {
  const container = document.getElementById("set-rows-container");
  const addButton = document.getElementById("add-set-row-btn");
  const template = document.getElementById("set-row-template");

  if (!container || !addButton || !template) {
    return;
  }

  function updateRowLabels() {
    const rows = container.querySelectorAll(".set-row");
    rows.forEach(function (row, idx) {
      const badge = row.querySelector(".set-row-index");
      if (badge) {
        badge.textContent = "#" + (idx + 1);
      }
      const removeBtn = row.querySelector(".remove-set-row-btn");
      if (removeBtn) {
        removeBtn.disabled = rows.length === 1;
      }
    });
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
      row.remove();
      updateRowLabels();
    }
  });

  updateRowLabels();
});
