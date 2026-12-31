const input = document.querySelector("input");
function filter() {
  const query = input.value.trim().toLowerCase();
  for (const item of document.querySelectorAll("[data-key]")) {
    item.hidden = !(item.textContent + item.dataset.key)
      .toLowerCase()
      .includes(query);
  }
  for (const group of document.querySelectorAll(".group")) {
    group.hidden = !group.querySelector("[data-key]:not([hidden])");
  }
  document.querySelector("[role=status]").hidden = !!document.querySelector(
    ".group:not([hidden])",
  );
}
input.addEventListener("input", filter);
window.addEventListener("pageshow", filter);
