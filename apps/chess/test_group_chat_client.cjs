const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

function element() {
  return {
    children: [],
    addEventListener(name, callback) { this[name] = callback; },
    append(...nodes) {
      for (const node of nodes) {
        node.remove();
        this.children.push(node);
        node.parentElement = this;
      }
    },
    prepend(...nodes) { this.children.unshift(...nodes); },
    replaceChildren() { this.children.length = 0; },
    insertBefore(node, before) {
      node.remove();
      this.children.splice(this.children.indexOf(before), 0, node);
      node.parentElement = this;
    },
    remove() {
      const parent = this.parentElement;
      if (parent) parent.children.splice(parent.children.indexOf(this), 1);
      this.parentElement = null;
    },
    setAttribute() {},
  };
}

function chatPage(replies) {
  const controls = Object.fromEntries(
    ['form', 'text', 'image', 'send', 'older', 'log', 'load-status', 'send-status', 'expand', 'close']
      .map(name => [name, element()]),
  );
  controls.text.value = '';
  controls.image.value = '';
  controls.form.elements = {csrfmiddlewaretoken: {value: 'token'}};
  controls.form.reset = () => { controls.text.value = ''; controls.image.value = ''; };
  const home = element();
  const chat = Object.assign(element(), {
    dataset: {url: '/chess/group/1/chat/'},
    querySelector: selector => controls[selector.slice('[data-chat-'.length, -1)],
  });
  const dialog = Object.assign(element(), {
    open: false,
    querySelector: () => controls.close,
    showModal() { this.open = true; },
    close() { this.open = false; this.onClose?.(); },
    addEventListener(name, callback) { this[name === 'close' ? 'onClose' : name] = callback; },
  });
  home.append(chat, dialog);
  let focused;
  controls.close.focus = () => { focused = controls.close; };
  controls.expand.focus = () => { focused = controls.expand; };
  Object.assign(controls.log, {clientHeight: 100, scrollHeight: 800, scrollTop: 0});
  const requests = [];
  const document = {
    hidden: false,
    addEventListener() {},
    createElement: element,
    querySelector: selector => selector === '[data-group-chat]' ? chat : dialog,
  };
  const reply = (body, status = 200) => ({ok: status < 400, status, json: async () => body});
  let refresh;
  let uuid = 0;
  const script = fs.readFileSync(path.join(__dirname, 'static/chess/js/group_chat.js'), 'utf8');
  vm.runInNewContext(script, {
    document,
    fetch: async (url, options) => { requests.push({url, options}); return replies.shift() ?? reply({items: []}); },
    URL,
    location: {href: 'https://example.test/chess/group/1/'},
    crypto: {randomUUID: () => 'draft-' + ++uuid},
    FormData: class extends Map { constructor() { super([['text', controls.text.value]]); } },
    setInterval: callback => { refresh = callback; return 1; },
    clearInterval() {},
  });
  return {controls, requests, home, chat, dialog, focused: () => focused, poll: () => refresh()};
}

const stamp = '2026-12-16T14:00:00Z';
function page(items, more = false, status = 200) {
  return {ok: status < 400, status, json: async () => ({items, more})};
}
const waitForMount = () => new Promise(resolve => setImmediate(resolve));

// spectra-scenario: group-chat / A member expands and closes a chat in progress
test('keeps the same draft, attachment, history and polling while switching views', async () => {
  const message = id => ({id, author: 'A', created_at: stamp, text: id});
  const {controls, requests, home, chat, dialog, focused, poll} = chatPage([
    page([message('9')], true), page([message('7')]), page([], false, 503),
    page([message('10')]), page([], false, 201), page([]),
  ]);
  await waitForMount();
  await controls.older.click();
  controls.text.value = 'Draft';
  controls.image.value = 'selected.png';
  const event = {preventDefault() {}};
  await controls.form.submit(event);
  controls.log.scrollTop = 80;

  controls.expand.click();
  assert.equal(dialog.open, true);
  assert.equal(chat.parentElement, dialog);
  assert.equal(focused(), controls.close);
  assert.equal(controls.log.scrollTop, 80);
  await poll();
  assert.equal(requests[3].url.searchParams.get('after'), '9');
  assert.deepEqual(controls.log.children.map(item => item.children.at(-1).textContent), ['7', '9', '10']);

  controls.close.click();
  assert.equal(chat.parentElement, home);
  assert.equal(focused(), controls.expand);
  controls.expand.click();
  let canceled = false;
  dialog.cancel({preventDefault() { canceled = true; }});
  assert.equal(canceled, true);
  assert.equal(dialog.open, false);
  assert.equal(focused(), controls.expand);
  assert.equal(controls.log.scrollTop, 80);
  assert.equal(controls.text.value, 'Draft');
  assert.equal(controls.image.value, 'selected.png');
  await controls.form.submit(event);
  assert.equal(requests[2].options.body.get('request_id'), requests[4].options.body.get('request_id'));
});

// spectra-scenario: group-chat / An eligible author sends a message with a profile avatar
// spectra-scenario: group-chat / An avatar is unavailable or access has ended
test('shows authorized avatar paths and falls back when an avatar cannot load', async () => {
  const message = (id, avatar_url) => ({id, avatar_url, author: 'A', created_at: stamp});
  const avatarUrl = '/chess/group/1/chat/9/avatar/';
  const {controls, dialog, chat} = chatPage([page([
    message('9', avatarUrl), message('8', null),
    message('7', 'https://external.test/chess/group/1/chat/7/avatar/'),
  ])]);
  await waitForMount();
  const avatars = controls.log.children.map(item => item.children[0].children[0]);
  assert.equal(avatars[0].children[0].src, avatarUrl);
  assert.equal(avatars[1].children.length, 0);
  assert.equal(avatars[2].children.length, 0);
  controls.expand.click();
  assert.equal(chat.parentElement, dialog);
  assert.equal(avatars[0].children[0].src, avatarUrl);
  avatars[0].children[0].error();
  assert.equal(avatars[0].children.length, 0);
  assert.equal(avatars[0].textContent, '♟');
});

// spectra-scenario: group-chat / A second member sees a new message and its image
test('polls from the most recent message and displays its image', async () => {
  const first = {id: '9007199254740993', author: 'A', created_at: stamp, text: 'First'};
  const image = '/chess/group/1/chat/9007199254740994/image/';
  const next = {id: '9007199254740994', author: 'B', created_at: stamp, text: 'Second', image_url: image};
  const {controls, requests, poll} = chatPage([page([first]), page([next])]);
  await waitForMount();
  await poll();
  assert.equal(requests[1].url.searchParams.get('after'), first.id);
  assert.equal(controls.log.children.length, 2);
  assert.equal(controls.log.children[1].children.at(-1).src, image);
});

test('older pages are inserted before the current history and use its oldest cursor', async () => {
  const initial = {id: '9', author: 'A', created_at: stamp, text: 'Newest'};
  const earlier = {id: '7', author: 'A', created_at: stamp, text: 'Older'};
  const {controls, requests} = chatPage([page([initial], true), page([earlier])]);
  await waitForMount();
  assert.equal(controls.older.hidden, false);
  await controls.older.click();
  assert.equal(requests[1].url.searchParams.get('before'), initial.id);
  assert.deepEqual(controls.log.children.map(item => item.children.at(-1).textContent), ['Older', 'Newest']);
  assert.equal(controls.older.hidden, true);
});

// spectra-scenario: group-chat / A failed or retried submission preserves history
test('retains the draft and reuses its key when a POST fails', async () => {
  const {controls, requests} = chatPage([page([]), page([], false, 503), page([], false, 201), page([])]);
  await waitForMount();
  controls.text.value = 'Keep this draft';
  const event = {preventDefault() {}};
  await controls.form.submit(event);
  assert.equal(controls.text.value, 'Keep this draft');
  assert.equal(controls.send.disabled, false);
  await controls.form.submit(event);
  assert.equal(requests[1].options.body.get('request_id'), requests[2].options.body.get('request_id'));
  assert.equal(controls.text.value, '');
});

// spectra-scenario: group-chat / Outsiders and removed members cannot open old chat links
test('clears the conversation and disables sending when access is revoked', async () => {
  const prior = {id: '1', author: 'A', text: 'Old', created_at: stamp};
  const {controls, poll} = chatPage([page([prior]), page([], false, 404)]);
  await waitForMount();
  await poll();
  assert.equal(controls.log.children.length, 0);
  assert.equal(controls.send.disabled, true);
});
