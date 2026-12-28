const sheet = document.getElementById("sheet");
const rollResult = document.getElementById("roll_result");
let hasUnsavedChanges = false;

function describeRoll(name, { roll, modifier, total }) {
  const sign = modifier < 0 ? "-" : "+";
  const natural = { 1: " Natural 1!", 20: " Natural 20!" }[roll] ?? "";
  return `${name}: ${roll} ${sign} ${Math.abs(modifier)} = ${total}.${natural}`;
}

async function rollCheck({ checkType, check }) {
  const name = {
    stat: `${check} check`,
    skill: check,
    save: `${check} save`,
    death: "Death save",
  }[checkType];
  try {
    const response = await fetch(sheet.dataset.rollUrl, {
      method: "POST",
      body: new URLSearchParams({ check_type: checkType, check }),
    });
    if (!response.ok) {
      throw new Error(`The server returned ${response.status}`);
    }
    rollResult.textContent = describeRoll(name, await response.json());
  } catch (error) {
    console.error(error);
    rollResult.textContent = "The roll failed. Try again.";
  }
}

for (const button of sheet.querySelectorAll("[data-check-type]")) {
  button.addEventListener("click", () => rollCheck(button.dataset));
}

sheet.addEventListener("input", () => {
  hasUnsavedChanges = true;
});
sheet.addEventListener("submit", () => {
  hasUnsavedChanges = false;
});
window.addEventListener("beforeunload", (event) => {
  if (hasUnsavedChanges) {
    event.preventDefault();
  }
});
