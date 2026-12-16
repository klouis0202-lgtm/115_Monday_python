const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const script = fs.readFileSync(path.join(__dirname, "static/core/js/workspace_notifications.js"), "utf8");

function loadPanel({stale = false} = {}) {
  const expectedItems = [
    { id: "14", version: "21", summary: "New chat", unread: true, url: "/chess/group/1/#group-chat" },
    { id: "15", summary: "No destination", unread: true },
  ];
  const dot = { hidden: true };
  const handlers = {};
  const requests = [];
  const nodes = {
    "[data-notification-status]": {},
    "[data-notification-items]": { replaceChildren(...children) { this.children = children; } },
    "[data-unread-dot]": dot,
    "[data-unread-label]": { hidden: true },
    "[name=csrfmiddlewaretoken]": { value: "csrf" },
  };
  const panel = {
    open: false,
    dataset: { workspaceNotifications: "/workspace/notifications/" },
    querySelector: name => nodes[name],
    addEventListener: (type, callback) => { handlers[type] = callback; },
  };
  const document = {
    hidden: false,
    querySelector: () => panel,
    createElement: tag => ({
      tag, dataset: {}, classes: new Set(),
      append(...children) { this.children = children; },
      addEventListener(type, callback) { this[type] = callback; },
      setAttribute(name, value) { this[name] = value; },
      get classList() { return this.classes; },
    }),
    addEventListener: (type, callback) => { handlers[type] = callback; },
  };
  vm.runInNewContext(script, {
    document,
    window: {addEventListener: (type, callback) => { handlers[type] = callback; }},
    URLSearchParams,
    setInterval(callback) { handlers.interval = callback; },
    async fetch(url, options) {
      requests.push({ url, options });
      return { ok: true, async json() {
        if (options?.method === "POST") {
          return { unread: requests.filter(entry => entry.options?.method === "POST").length < 2 || stale,
            marked_read: !stale };
        }
        return { items: expectedItems, unread: true };
      } };
    },
  });
  return { document, dot, handlers, panel, requests, items: nodes["[data-notification-items]"] };
}

// spectra-scenario: workspace-notifications / Several messages from the same group produce one unread entry
test("a visible workspace refetches unread status while the panel is closed", async () => {
  const { document, dot, handlers, requests } = loadPanel();
  document.hidden = true;
  await handlers.interval();
  assert.equal(requests.length, 0);
  document.hidden = false;
  await handlers.visibilitychange();
  assert.equal(requests[0].url, "/workspace/notifications/?status=1");
  assert.equal(dot.hidden, false);
});

// spectra-scenario: workspace-notifications / Opening the panel and selecting a notification have different effects
// spectra-scenario: workspace-notifications / A notification without a destination can be marked read
test("opening leaves both unread and activation greys only the selected notification", async () => {
  const { handlers, panel, requests, items, dot } = loadPanel();
  panel.open = true;
  await handlers.toggle();
  const [chat, text] = items.children;
  assert.equal(requests.length, 1);
  assert.equal(dot.hidden, false);
  assert.equal(chat.children[0].href, "/chess/group/1/#group-chat");
  assert.equal(text.children[0].tag, "button");
  await chat.children[0].click({type: "click", button: 0});
  assert.equal(requests[1].options.body.toString(), "versions=14%3A21");
  assert.equal(chat.dataset.notificationState, "read");
  assert.equal(text.dataset.notificationState, "unread");
  assert.equal(dot.hidden, false);
  assert.equal(chat.children[0].href, "/chess/group/1/#group-chat");
  await text.children[0].click({type: "click", detail: 0});
  assert.equal(requests[2].options.body.toString(), "ids=15");
  assert.equal(text.dataset.notificationState, "read");
  assert.equal(dot.hidden, true);
});

// spectra-scenario: workspace-notifications / A chat notification updates before acknowledgement
test("a stale chat version keeps its unread state and its notification link", async () => {
  const { handlers, panel, requests, items, dot } = loadPanel({stale: true});
  panel.open = true;
  await handlers.toggle();
  const [chat] = items.children;
  await chat.children[0].click({type: "click", button: 0});
  assert.equal(requests[1].options.body.toString(), "versions=14%3A21");
  assert.equal(requests[1].options.keepalive, true);
  assert.equal(chat.dataset.notificationState, "unread");
  assert.equal(dot.hidden, false);
});
