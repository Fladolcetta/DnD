const createType = document.getElementById("create_type");
const race = document.getElementById("race");
const characterClass = document.getElementById("character_class");
const stats = document.getElementById("stats");
const skills = document.getElementById("skills");
const skillsLegend = document.getElementById("skills_legend");
const skillBoxes = [...skills.querySelectorAll("input")];

function updateForm() {
  // Disabled fields aren't checked or sent
  const isRolled = createType.value === "roll";
  for (const fieldset of [stats, skills]) {
    fieldset.hidden = fieldset.disabled = isRolled;
  }
  updateSkills();
}

function updateSkills() {
  const classData = characterClass.selectedOptions[0].dataset;
  const classSkills = classData.skills.split("|");
  const raceSkills = race.selectedOptions[0].dataset.skills.split("|");
  const numSkills = Number(classData.numSkills);

  for (const box of skillBoxes) {
    const isOption =
      classSkills.includes(box.value) && !raceSkills.includes(box.value);
    box.parentElement.hidden = !isOption;
    box.checked = box.checked && isOption;
  }
  const numChecked = skillBoxes.filter((box) => box.checked).length;
  for (const box of skillBoxes) {
    box.disabled =
      box.parentElement.hidden || (!box.checked && numChecked >= numSkills);
    box.setCustomValidity("");
  }
  skillsLegend.textContent = `Skills: choose ${numSkills} (${numChecked} chosen)`;
  // Changing the class can leave too many checked
  if (numChecked !== numSkills) {
    skillBoxes
      .find((box) => !box.disabled)
      .setCustomValidity(`Choose ${numSkills} skills.`);
  }
}

createType.addEventListener("change", updateForm);
for (const element of [race, characterClass, skills]) {
  element.addEventListener("change", updateSkills);
}
// The browser can restore an earlier choice when going back to this page
window.addEventListener("pageshow", updateForm);
