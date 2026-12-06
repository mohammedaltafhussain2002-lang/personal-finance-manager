document.addEventListener("DOMContentLoaded", () => {
  const kindSelect = document.getElementById("kind-select");
  if (!kindSelect) return;
  const categorySelect = document.querySelector('select[name="category_id"]');
  const updateCategories = () => {
    const kind = kindSelect.value;
    let firstVisible = null;
    [...categorySelect.options].forEach(option => {
      const visible = option.dataset.kind === kind;
      option.hidden = !visible;
      if (visible && firstVisible === null) firstVisible = option;
    });
    if (firstVisible) firstVisible.selected = true;
  };
  kindSelect.addEventListener("change", updateCategories);
  updateCategories();
});
