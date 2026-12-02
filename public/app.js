const $ = (selector) => document.querySelector(selector);
const icons = {
  code: "</>",
  layers: "▱",
  spark: "✳",
  shield: "◈",
  cloud: "☁",
  target: "◎",
  book: "▤",
};

let catalog = [];
let settings = {};
let filter = "All courses";
let timer;

function el(tag, cls, txt) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (txt !== undefined) node.textContent = txt;
  return node;
}

function notify(txt) {
  const toast = $("#toast");
  toast.textContent = txt;
  toast.hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => (toast.hidden = true), 4000);
}

function enrollLink(anchor, url) {
  anchor.href = url || "#bundle";
  if (url) {
    anchor.target = "_blank";
    anchor.rel = "noopener noreferrer";
  } else {
    anchor.removeAttribute("target");
    anchor.removeAttribute("rel");
  }
  anchor.onclick = (event) => {
    if (!url) {
      event.preventDefault();
      const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)",
      ).matches;
      $("#bundle").scrollIntoView({
        behavior: reducedMotion ? "auto" : "smooth",
      });
      notify("Enrollment is not open yet. Please check back later.");
    }
  };
}

function setupNavigation() {
  const button = $("#nav-toggle");
  const navigation = $("#primary-nav");

  function setOpen(open) {
    button.setAttribute("aria-expanded", String(open));
    button.setAttribute("aria-label", open ? "Close navigation menu" : "Open navigation menu");
    navigation.classList.toggle("is-open", open);
  }

  button.addEventListener("click", () => {
    setOpen(button.getAttribute("aria-expanded") !== "true");
  });
  navigation.addEventListener("click", (event) => {
    if (event.target.closest("a")) setOpen(false);
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && button.getAttribute("aria-expanded") === "true") {
      setOpen(false);
      button.focus();
    }
  });
}

function filters() {
  const wrapper = $("#filters");
  wrapper.replaceChildren();
  const categories = ["All courses", ...new Set(catalog.map((course) => course.category))];

  for (const category of categories) {
    const button = el(
      "button",
      "filter" + (filter === category ? " active" : ""),
      category,
    );
    button.type = "button";
    button.setAttribute("aria-pressed", String(filter === category));
    button.onclick = () => {
      filter = category;
      filters();
      render();
    };
    wrapper.append(button);
  }
}

function render() {
  const grid = $("#course-grid");
  grid.replaceChildren();
  const courses = catalog.filter(
    (course) => filter === "All courses" || course.category === filter,
  );
  $("#course-count").textContent = `${courses.length} ${
    courses.length === 1 ? "course" : "courses"
  }`;

  if (!courses.length) {
    grid.append(
      el(
        "div",
        "empty",
        "The course library is being prepared. Check back for newly published courses.",
      ),
    );
    return;
  }

  for (const course of courses) {
    const article = el("article", "course-card");
    const top = el("div", "card-line");
    top.append(
      el("span", "course-icon", icons[course.icon] || icons.book),
      el("span", "course-category", course.category),
    );
    article.append(
      top,
      el("h3", "", course.title),
      el("p", "", course.description),
    );

    const tags = el("div", "tags");
    for (const topic of course.topics
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean)) {
      tags.append(el("span", "tag", topic));
    }
    article.append(tags);

    const bottom = el("div", "card-bottom");
    const link = el("a", "card-link", "Get access ↗");
    enrollLink(link, course.form_url || settings.form_url);
    bottom.append(el("span", "", course.level || "All levels"), link);
    article.append(bottom);
    grid.append(article);
  }
}

async function init() {
  try {
    const response = await fetch("/api/catalog");
    if (!response.ok) throw Error();
    const data = await response.json();
    catalog = data.courses;
    settings = data.settings;
    $("#announcement").textContent = settings.announcement;
    $("#description").textContent = settings.description;
    $("#hero-count").textContent = catalog.length
      ? `${catalog.length} courses`
      : "Explore";

    if (settings.price !== "") {
      $("#price").textContent = new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2,
      }).format(Number(settings.price));
      $("#price-caption").textContent = "Bundle price in Indian rupees (INR).";
    }

    $("#enrollment-note").textContent = settings.form_url
      ? settings.payment_note
      : "Enrollment link coming soon.";
    document
      .querySelectorAll(".enroll")
      .forEach((anchor) => enrollLink(anchor, settings.form_url));

    if (settings.contact_email) {
      $("#contact").href = "mailto:" + settings.contact_email;
      $("#contact").hidden = false;
      const subject = encodeURIComponent("Student feedback");
      const body = encodeURIComponent(
        "Hi,\n\nI would like to share feedback about LearnMoreinLessAmount.\n\n",
      );
      $("#feedback-link").href =
        `mailto:${settings.contact_email}?subject=${subject}&body=${body}`;
      $("#feedback-link").hidden = false;
      $("#feedback-note").textContent =
        "Your email app will open so you can share your experience directly.";
    }

    filters();
    render();
  } catch (error) {
    $("#course-grid").textContent =
      "Could not load the catalog. Please refresh the page.";
  }
}

setupNavigation();
$("#year").textContent = new Date().getFullYear();
init();
