const REFRESH_MS = 10_000;

const rows = document.querySelector("#targets");
const message = document.querySelector("#message");
const form = document.querySelector("#add-form");
const tokenInput = document.querySelector("#token");

// sessionStorage is cleared when the tab closes.
tokenInput.value = sessionStorage.getItem("token") ?? "";
tokenInput.addEventListener("input", () => {
  sessionStorage.setItem("token", tokenInput.value.trim());
});

function showMessage(text, isError = false) {
  message.textContent = text;
  message.classList.toggle("error", isError);
  message.hidden = text === "";
}

async function api(method, path, body) {
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  if (method !== "GET") headers["Authorization"] = `Bearer ${tokenInput.value.trim()}`;

  const response = await fetch(path, {
    method,
    headers,
    body: body && JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.details?.[0]?.msg ?? data.error);
  }
  return data;
}

// Names and URLs come from users, so they are only ever set with textContent.
function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function cell(...children) {
  const td = element("td");
  td.append(...children);
  return td;
}

function statusBadge(target, stats) {
  if (!target.enabled) return element("span", "Paused", "badge");
  if (stats.last_ok === null) return element("span", "Waiting", "badge");
  if (stats.last_ok) return element("span", "Up", "badge up");

  const badge = element("span", "Down", "badge down");
  badge.title = stats.last_error ?? `HTTP ${stats.last_status_code}`;
  return badge;
}

function actionButton(label, action) {
  const button = element("button", label, "secondary small");
  button.type = "button";
  button.addEventListener("click", () => run(action));
  return button;
}

function targetRow(target, stats) {
  const link = element("a", target.name);
  link.href = target.url; // the API accepts only http and https URLs
  link.title = target.url;
  link.rel = "noreferrer";

  const milliseconds = (value) => (value === null ? "–" : `${value} ms`);
  const path = `/api/targets/${target.id}`;

  const row = element("tr");
  row.append(
    cell(statusBadge(target, stats)),
    cell(link),
    cell(stats.uptime_percent === null ? "–" : `${stats.uptime_percent}%`),
    cell(milliseconds(stats.avg_latency_ms)),
    cell(milliseconds(stats.p95_latency_ms)),
    cell(
      stats.last_checked_at
        ? new Date(stats.last_checked_at).toLocaleTimeString()
        : "–",
    ),
    cell(
      actionButton(target.enabled ? "Pause" : "Resume", () =>
        api("PATCH", path, { enabled: !target.enabled }),
      ),
      " ",
      actionButton("Delete", async () => {
        if (confirm(`Delete ${target.name} and its history?`)) {
          await api("DELETE", path);
        }
      }),
    ),
  );
  return row;
}

async function refresh() {
  const [targets, allStats] = await Promise.all([
    api("GET", "/api/targets"),
    api("GET", "/api/targets/stats"),
  ]);
  const statsById = new Map(allStats.map((stats) => [stats.target_id, stats]));

  // A target added between the two requests appears on the next refresh.
  const known = targets.filter((target) => statsById.has(target.id));
  rows.replaceChildren(
    ...known.map((target) => targetRow(target, statsById.get(target.id))),
  );
  if (known.length === 0) {
    const empty = cell("No targets yet. Add the first one below.");
    empty.colSpan = 7;
    const row = element("tr");
    row.append(empty);
    rows.append(row);
  }
}

// Run an action, reload the table, and show any error to the user.
async function run(action) {
  try {
    showMessage("");
    await action();
    await refresh();
  } catch (error) {
    showMessage(error.message, true);
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  run(async () => {
    await api("POST", "/api/targets", {
      name: form.elements.name.value,
      url: form.elements.url.value,
      interval_seconds: Number(form.elements.interval.value),
    });
    form.reset();
  });
});

let connectionLost = false;
async function refreshPeriodically() {
  try {
    await refresh();
    if (connectionLost) showMessage("");
    connectionLost = false;
  } catch {
    connectionLost = true;
    showMessage("Can't reach Pulse. Trying again…", true);
  }
  setTimeout(refreshPeriodically, REFRESH_MS);
}

refreshPeriodically();
