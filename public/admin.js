const $ = (selector) => document.querySelector(selector);

let csrf = "";
let data = {};
let editing = null;
let timer;

const icons = {
  code: "</>",
  layers: "▱",
  spark: "✳",
  shield: "◈",
  cloud: "☁",
  target: "◎",
  book: "▤",
};

function el(tag, cls, txt) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (txt !== undefined) node.textContent = txt;
  return node;
}

async function api(url, method = "GET", payload) {
  const options = { method, headers: {} };
  if (method !== "GET") {
    options.headers["X-CSRF-Token"] = csrf;
    if (payload !== undefined) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(payload);
    }
  }
  const response = await fetch(url, options);
  const result = await response.json();
  if (!response.ok) {
    const error = Error(result.error || "Request failed");
    error.status = response.status;
    throw error;
  }
  return result;
}

function notify(message) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => (toast.hidden = true), 4000);
}

function loginView() {
  csrf = "";
  $("#dashboard").hidden = true;
  $("#login").hidden = false;
}

async function load() {
  try {
    data = await api("/api/admin");
    csrf = data.csrf;
    $("#login").hidden = true;
    $("#dashboard").hidden = false;
    draw();
  } catch (error) {
    loginView();
    if (error.status !== 401) $("#login-error").textContent = error.message;
  }
}

function draw() {
  const form = $("#settings-form");
  for (const [key, value] of Object.entries(data.settings)) {
    if (form.elements[key]) form.elements[key].value = value;
  }

  $("#total").textContent = data.courses.length;
  $("#published").textContent = data.courses.filter((course) => course.published).length;
  $("#stat-price").textContent =
    data.settings.price === ""
      ? "Not set"
      : new Intl.NumberFormat("en-IN", {
          style: "currency",
          currency: "INR",
          maximumFractionDigits: 2,
        }).format(Number(data.settings.price));

  const list = $("#admin-courses");
  list.replaceChildren();
  if (!data.courses.length) {
    list.append(el("p", "", "No courses yet. Add a course to begin."));
  }

  for (const course of data.courses) {
    const row = el("div", "admin-course");
    const info = el("div", "course-info");
    info.append(
      el("strong", "", course.title),
      el("small", "", course.category + " · " + (course.level || "All levels")),
    );

    const edit = el("button", "btn small secondary", "Edit");
    const remove = el("button", "btn small danger", "Delete");
    edit.onclick = () => openEditor(course);
    remove.onclick = async () => {
      if (!confirm("Delete " + course.title + "? This cannot be undone.")) return;
      try {
        await api("/api/courses/" + course.id, "DELETE");
        await load();
        notify("Course deleted.");
      } catch (error) {
        notify(error.message);
      }
    };

    row.append(
      el("span", "course-icon", icons[course.icon] || icons.book),
      info,
      el(
        "span",
        "status" + (course.published ? " live" : ""),
        course.published ? "Published" : "Draft",
      ),
      edit,
      remove,
    );
    list.append(row);
  }
}

$("#login-form").onsubmit = async (event) => {
  event.preventDefault();
  $("#login-error").textContent = "";
  try {
    await api("/api/login", "POST", { password: $("#password").value });
    $("#password").value = "";
    await load();
  } catch (error) {
    $("#login-error").textContent = error.message;
  }
};

$("#password-toggle").onclick = (event) => {
  const button = event.currentTarget;
  const password = $("#password");
  const visible = password.type === "password";
  password.type = visible ? "text" : "password";
  button.textContent = visible ? "Hide" : "Show";
  button.setAttribute("aria-label", visible ? "Hide password" : "Show password");
  button.setAttribute("aria-pressed", String(visible));
};

$("#logout").onclick = async () => {
  try {
    await api("/api/logout", "POST");
    loginView();
  } catch (error) {
    notify(error.message);
  }
};

$("#settings-form").onsubmit = async (event) => {
  event.preventDefault();
  const status = $("#settings-status");
  status.textContent = "";
  try {
    await api(
      "/api/settings",
      "PUT",
      Object.fromEntries(new FormData(event.target)),
    );
    await load();
    status.textContent = "Saved successfully.";
    notify("Website settings updated.");
  } catch (error) {
    status.textContent = error.message;
  }
};

function openEditor(course = null) {
  editing = course ? course.id : null;
  const form = $("#course-form");
  form.reset();
  $("#dialog-title").textContent = course ? "Edit course" : "Add course";
  $("#course-error").textContent = "";

  if (course) {
    for (const [key, value] of Object.entries(course)) {
      if (form.elements[key] && key !== "published") {
        form.elements[key].value = value;
      }
    }
    form.elements.published.checked = !!course.published;
  }
  $("#course-dialog").showModal();
}

$("#add-course").onclick = () => openEditor();
$("#close-dialog").onclick = () => $("#course-dialog").close();
$("#course-form").onsubmit = async (event) => {
  event.preventDefault();
  const form = event.target;
  const payload = Object.fromEntries(new FormData(form));
  payload.published = form.elements.published.checked;
  $("#course-error").textContent = "";

  try {
    await api(
      "/api/courses" + (editing ? "/" + editing : ""),
      editing ? "PUT" : "POST",
      payload,
    );
    $("#course-dialog").close();
    await load();
    notify("Course saved.");
  } catch (error) {
    $("#course-error").textContent = error.message;
  }
};

load();
