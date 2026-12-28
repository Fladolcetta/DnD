const rollCheck = document.getElementById("roll_check");
const checkType = document.getElementById("check_type");
const statSelect = document.getElementById("stat_select");
const skillSelect = document.getElementById("skill_select");
const rollResult = document.getElementById("roll_result");

function updateSelects() {
  statSelect.hidden = !["stat", "save"].includes(checkType.value);
  skillSelect.hidden = checkType.value !== "skill";
}

async function roll() {
  const shownSelect = [statSelect, skillSelect].find((item) => !item.hidden);
  const check = shownSelect ? shownSelect.value : "";
  try {
    const response = await fetch(rollCheck.dataset.url, {
      method: "POST",
      body: new URLSearchParams({ check_type: checkType.value, check }),
    });
    if (!response.ok) {
      throw new Error(`The server returned ${response.status}`);
    }
    rollResult.textContent = (await response.json()).result;
  } catch (error) {
    console.error(error);
    rollResult.textContent = "The roll failed. Try again.";
  }
}

checkType.addEventListener("change", updateSelects);
window.addEventListener("pageshow", updateSelects);
document.getElementById("roll_button").addEventListener("click", roll);
