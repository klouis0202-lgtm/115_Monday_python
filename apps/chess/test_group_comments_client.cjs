const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const stamp = '2026-12-16T14:00:00Z';
const reply = (data, status = 200) => ({ok: status < 400, status, json: async () => data});
const comment = (id, text) => ({id, author: 'Player A', text, created_at: stamp});
const settle = () => new Promise(resolve => setImmediate(resolve));

function element() {
  return {
    children: [],
    addEventListener(name, callback) { this[name] = callback; },
    remove() { this.removed = true; },
    setAttribute(name, value) { this[name] = value; },
    append(...nodes) { this.children.push(...nodes); },
    prepend(...nodes) { this.children.unshift(...nodes); },
    replaceChildren(...nodes) { this.children = nodes; },
  };
}

function openBoard(responses) {
  const controls = Object.fromEntries(
    ['form', 'text', 'send', 'older', 'refresh', 'list', 'load-status', 'send-status', 'expand']
      .map(name => [name, element()]),
  );
  controls.form.elements = {csrfmiddlewaretoken: {value: 'csrf'}};
  controls.form.reset = () => { controls.text.value = ''; };
  const requests = [];
  let sequence = 0;
  let focused;
  const home = {
    insertBefore(node) { node.parentElement = this; },
  };
  const board = {
    dataset: {url: '/chess/group/1/shared-games/1/comments/'},
    parentElement: home,
    querySelector: selector => controls[selector.slice('[data-comments-'.length, -1)],
  };
  const modalEvents = {};
  const close = {...element(), focus: () => { focused = close; }};
  const dialog = {
    open: false,
    querySelector: () => close,
    addEventListener(name, callback) { modalEvents[name] = callback; },
    append(node) { node.parentElement = this; },
    showModal() { this.open = true; },
    close() { this.open = false; modalEvents.close?.(); },
  };
  controls.expand.focus = () => { focused = controls.expand; };
  const document = {
    createElement: element,
    querySelector: selector => selector === '[data-group-comments]' ? board : dialog,
  };
  vm.runInNewContext(readFileSync(path.join(__dirname, 'static/chess/js/group_comments.js'), 'utf8'), {
    document,
    fetch: async (url, options) => {
      requests.push({url, options});
      return responses.shift();
    },
    FormData: class extends Map { constructor() { super([['text', controls.text.value]]); } },
    URL,
    location: {href: 'https://example.test/'},
    crypto: {randomUUID: () => 'comment-' + ++sequence},
  });
  return {controls, requests, board, home, dialog, close, focused: () => focused};
}

// spectra-scenario: group-shared-games / One game is shared to two groups
test('uses the share endpoint and keeps rendered comments as plain text', async () => {
  const {controls, requests} = openBoard([
    reply({items: [comment('2', '<mark>Chess move</mark>')], more: true}),
    reply({items: [comment('1', 'Earlier')], more: false}),
  ]);
  await settle();
  assert.equal(requests[0].url.pathname, '/chess/group/1/shared-games/1/comments/');
  assert.equal(controls.list.children[0].children.at(-1).textContent, '<mark>Chess move</mark>');
  await controls.older.click();
  assert.equal(requests[1].url.searchParams.get('before'), '2');
  assert.equal(controls.list.children[0].children.at(-1).textContent, 'Earlier');
  assert.equal(controls.older.hidden, true);
});

// spectra-scenario: group-shared-games / A member sees an updated avatar beside a comment
test('comment avatars use the share URL and keep the default if loading fails', async () => {
  const url = '/chess/group/1/shared-games/1/comments/2/avatar/';
  const {controls} = openBoard([reply({items: [
    {...comment('2', 'With avatar'), avatar_url: url},
    comment('3', 'Default avatar'),
    {...comment('4', 'Foreign URL'), avatar_url: 'https://outside.example/avatar/'},
  ]})]);
  await settle();
  const avatarFor = index => controls.list.children[index].children[0].children[0];
  const photo = avatarFor(0).children[0];
  assert.equal(photo.src, url);
  photo.error();
  assert.equal(photo.removed, true);
  for (const index of [1, 2]) {
    assert.equal(avatarFor(index).className, 'comment-avatar');
    assert.equal(avatarFor(index).children.length, 0);
  }
});

test('keeps failed drafts and reuses the send identifier until delivery succeeds', async () => {
  const entry = comment('1', 'Keep this draft');
  const {controls, requests} = openBoard([
    reply({items: [], more: false}), reply({}, 503), reply(entry, 201), reply({items: [entry], more: false}),
  ]);
  await settle();
  controls.text.value = entry.text;
  const event = {preventDefault() {}};
  await controls.form.submit(event);
  assert.equal(controls.text.value, entry.text);
  assert.equal(controls.send.disabled, false);
  await controls.form.submit(event);
  assert.equal(requests[1].options.body.get('request_id'), requests[2].options.body.get('request_id'));
  assert.equal(requests[2].options.headers['X-CSRFToken'], 'csrf');
  assert.equal(controls.text.value, '');
  assert.equal(controls.list.children[0].children.at(-1).textContent, entry.text);
});

// spectra-scenario: group-shared-games / An old share link loses access
test('revocation clears visible comments and disables the form', async () => {
  const {controls} = openBoard([reply({items: [comment('1', 'Earlier')]}), reply({}, 404)]);
  await settle();
  await controls.refresh.click();
  assert.equal(controls.list.children.length, 0);
  assert.equal(controls.send.disabled, true);
  assert.equal(controls.text.disabled, true);
});

// spectra-scenario: group-shared-games / A player expands the board while writing a comment
test('expand and close move the original board and retain its draft and pagination', async () => {
  const view = openBoard([
    reply({items: [comment('3', 'Latest')], more: true}),
    reply({items: [comment('2', 'Earlier')], more: true}),
    reply({items: [comment('1', 'Oldest')], more: false}),
  ]);
  const {controls, requests, board, home, dialog, close} = view;
  await settle();
  await controls.older.click();
  const entries = [...controls.list.children];
  controls.text.value = 'An unsent draft';
  controls.expand.click();
  assert.equal(dialog.open, true);
  assert.equal(board.parentElement, dialog);
  assert.equal(view.focused(), close);
  close.click();
  assert.equal(dialog.open, false);
  assert.equal(board.parentElement, home);
  assert.equal(view.focused(), controls.expand);
  controls.expand.click();
  dialog.close(); // Native Escape reaches the same close event.
  assert.equal(view.focused(), controls.expand);
  assert.equal(controls.text.value, 'An unsent draft');
  assert.deepEqual(controls.list.children, entries);
  assert.equal(requests.length, 2);
  await controls.older.click();
  assert.equal(requests[2].url.searchParams.get('before'), '2');
});
