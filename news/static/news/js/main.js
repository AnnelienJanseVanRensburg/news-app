/* Date display */
const DAYS = ["Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"];
const MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"];

const dateEl = document.getElementById("js-date");
if (dateEl) {
  const now = new Date();
  dateEl.textContent = DAYS[now.getDay()] + ", " + MONTHS[now.getMonth()] + " " + now.getDate() + ", " + now.getFullYear();
}

/* Theme toggle */
const html = document.documentElement;
const themeIcon = document.getElementById("themeIcon");

function applyTheme(theme) {
  html.setAttribute("data-theme", theme);
  localStorage.setItem("dn-theme", theme);
  if (themeIcon) {
    themeIcon.className = theme === "dark" ? "bi bi-sun-fill" : "bi bi-moon-fill";
  }
}

applyTheme(localStorage.getItem("dn-theme") || "dark");

const themeToggle = document.getElementById("themeToggle");
if (themeToggle) {
  themeToggle.addEventListener("click", function() {
    applyTheme(html.getAttribute("data-theme") === "dark" ? "light" : "dark");
  });
}

/* Mobile nav toggle */
const navToggle = document.getElementById("navToggle");
const navDrawer = document.getElementById("navDrawer");
if (navToggle && navDrawer) {
  navToggle.addEventListener("click", function() {
    navDrawer.classList.toggle("open");
  });
}
