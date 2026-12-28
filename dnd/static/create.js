const createType = document.getElementById("create_type");
const stats = document.getElementById("stats");

function updateStats() {
  // Disabled fields aren't checked or sent
  stats.hidden = stats.disabled = createType.value === "roll";
}

createType.addEventListener("change", updateStats);
// The browser can restore an earlier choice when going back to this page
window.addEventListener("pageshow", updateStats);
