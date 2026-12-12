// null이면 실제 시각을 사용합니다. 테스트 예: "2026-12-12T10:20:00+09:00" (지정한 시각에 고정).
const TEST_NOW = null;

const FESTIVAL_START = new Date("2026-12-12T10:00:00+09:00").getTime();
const FESTIVAL_END = new Date("2026-12-12T15:00:00+09:00").getTime();
const schedule = [
  { start: 0, end: 20, title: "개회(학생자치회 진행)", place: "체육관 2층 대강당(마소홀)" },
  { start: 20, end: 140, title: "1차 부스 운영", place: "4개 부스" },
  { start: 140, end: 190, title: "점심(급식)", place: "급식실" },
  { start: 190, end: 280, title: "2차 부스 운영", place: "4개 부스" },
  { start: 280, end: 300, title: "폐회·정리, 만족도 설문", place: "각 부스·교실" },
];

function currentTime() {
  if (TEST_NOW === null) return Date.now();
  // 시간대가 생략된 ISO 날짜·시각도 한국 시간으로 해석합니다.
  const value = /(?:Z|[+-]\d{2}:\d{2})$/i.test(TEST_NOW) ? TEST_NOW : `${TEST_NOW}+09:00`;
  const time = new Date(value).getTime();
  if (!Number.isFinite(time)) {
    throw new Error("TEST_NOW에 올바른 ISO 날짜·시각을 입력해 주세요. 예: 2026-12-12T10:20:00+09:00");
  }
  return time;
}

function initializeHome() {
  const status = document.getElementById("festival-status");
  const countdown = document.getElementById("countdown");
  const banner = document.getElementById("live-banner");
  const liveEvent = document.getElementById("live-event");
  const digits = ["days", "hours", "minutes", "seconds"].map((id) => document.getElementById(id));

  function setText(element, text) {
    if (element.textContent !== text) element.textContent = text;
  }

  function updateFestival() {
    const now = currentTime();
    const before = now < FESTIVAL_START;
    const during = now >= FESTIVAL_START && now < FESTIVAL_END;
    setText(status, before ? "축제 시작까지" : during ? "축제 진행 중" : "축제가 종료되었습니다");
    countdown.hidden = !before;
    if (before) {
      const remaining = Math.ceil((FESTIVAL_START - now) / 1000);
      const values = [
        Math.floor(remaining / 86400),
        Math.floor((remaining % 86400) / 3600),
        Math.floor((remaining % 3600) / 60),
        remaining % 60,
      ];
      values.forEach((value, index) => setText(digits[index], String(value).padStart(2, "0")));
    }
    banner.hidden = !during;
    if (during) {
      const minutes = (now - FESTIVAL_START) / 60000;
      const event = schedule.find((item) => minutes >= item.start && minutes < item.end);
      setText(liveEvent, `지금 진행 중: ${event.title} (${event.place})`);
    }
  }

  const menuToggle = document.querySelector(".menu-toggle");
  const nav = document.getElementById("main-nav");
  const mobile = window.matchMedia("(max-width: 767px)");

  function setMenu(open) {
    nav.hidden = mobile.matches && !open;
    menuToggle.setAttribute("aria-expanded", String(open));
    menuToggle.innerHTML = `<span aria-hidden="true">${open ? "×" : "☰"}</span> 메뉴 ${open ? "닫기" : "열기"}`;
  }

  function syncMenu() {
    const focusWillHide = mobile.matches ? nav.contains(document.activeElement) : document.activeElement === menuToggle;
    menuToggle.hidden = !mobile.matches;
    setMenu(false);
    if (focusWillHide) {
      (mobile.matches ? menuToggle : nav.querySelector("a")).focus();
    }
  }

  menuToggle.addEventListener("click", () => setMenu(menuToggle.getAttribute("aria-expanded") !== "true"));
  mobile.addEventListener("change", syncMenu);
  nav.querySelector(".nav-home").addEventListener("click", () => {
    setMenu(false);
    document.getElementById("home").focus();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && mobile.matches && menuToggle.getAttribute("aria-expanded") === "true") {
      setMenu(false);
      menuToggle.focus();
    }
  });
  document.querySelectorAll("[data-preparing]").forEach((button) => {
    button.addEventListener("click", () => window.alert("준비중입니다."));
  });

  syncMenu();
  updateFestival();
  window.setInterval(updateFestival, 1000);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) updateFestival();
  });
}

function initializePageMenu() {
  const menuButton = document.querySelector(".menu-button");
  const menu = document.querySelector(".nav-menu");

  menuButton.addEventListener("click", () => {
    const isOpen = menuButton.getAttribute("aria-expanded") === "true";
    menuButton.setAttribute("aria-expanded", String(!isOpen));
    menu.classList.toggle("is-open", !isOpen);
  });

  menu.addEventListener("click", (event) => {
    if (event.target.closest("a")) {
      menuButton.setAttribute("aria-expanded", "false");
      menu.classList.remove("is-open");
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && menu.classList.contains("is-open")) {
      menuButton.setAttribute("aria-expanded", "false");
      menu.classList.remove("is-open");
      menuButton.focus();
    }
  });
}

if (document.getElementById("home")) {
  initializeHome();
} else {
  initializePageMenu();
}
