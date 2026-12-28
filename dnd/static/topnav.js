var current = location.pathname;
if (current == "/load_character") {
  current = "/character_sheet";
}
// Error pages have no matching link
document.getElementById(current)?.classList.add("active");
