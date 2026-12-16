const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const listUrl = 'https://example.test/chess/group/17/shared-games/';
const scriptPath = path.join(__dirname, 'static/chess/js/group_home.js');

function entry(id, href = listUrl + id + '/') {
  const fields = {
    'a[data-share-link]': {textContent: `Game ${id} <b>`, getAttribute: () => href},
    '[data-share-result]': {textContent: ' Draw '},
    '[data-share-author]': {textContent: 'Player'},
    '[data-share-date]': {textContent: '2026/12/16'},
  };
  return {querySelector: selector => fields[selector]};
}

async function loadPreview({group = '17', entries = [], response = {}, error = false} = {}) {
  function element() {
    return {
      children: [],
      append(...children) { this.children.push(...children); },
    };
  }
  const link = {href: listUrl};
  const items = element();
  const status = {dataset: {empty: 'empty', unavailable: 'unavailable'}};
  const controls = {'[data-shared-list-link]': link, '[data-shared-items]': items, '[data-shared-status]': status};
  const root = {dataset: {sharedPreview: '17'}, querySelector: selector => controls[selector]};
  const list = {dataset: {sharedList: group}, querySelectorAll: () => entries};
  const requests = [];
  await vm.runInNewContext(fs.readFileSync(scriptPath, 'utf8'), {
    document: {querySelector: () => root, createElement: element},
    location: {origin: 'https://example.test'},
    URL,
    DOMParser: class { parseFromString() { return {querySelector: () => group ? list : null}; } },
    fetch: async (url, options) => {
      requests.push([url.href, options.mode, options.redirect]);
      if (error) throw new Error('offline');
      return {url: listUrl, ok: true, redirected: false, text: async () => '', ...response};
    },
  });
  return {link, items, status, requests};
}

// spectra-scenario: group-home-presentation / Preview shows the first three visible shares
test('renders three entries in list order with text and the exact replay links', async () => {
  const {items, requests, status} = await loadPreview({entries: [entry(9), entry(8), entry(5), entry(2)]});
  assert.deepEqual(requests, [[listUrl, 'same-origin', 'error']]);
  const links = items.children.map(item => item.children[0]);
  assert.deepEqual(links.map(link => link.href), ['9', '8', '5'].map(id => listUrl + id + '/'));
  assert.equal(links[0].children[0].textContent, 'Game 9 <b>');
  assert.equal(links[0].children[1].textContent, 'Draw · Player · 2026/12/16');
  assert.equal(status.hidden, true);
});

// spectra-scenario: group-home-presentation / Empty or unavailable preview retains access to the list
test('keeps navigation available for a genuinely empty response', async () => {
  const {items, status, link} = await loadPreview();
  assert.equal(items.children.length, 0);
  assert.equal(status.textContent, 'empty');
  assert.equal(link.href, listUrl);
});

// spectra-scenario: group-home-presentation / Empty or unavailable preview retains access to the list
test('rejects unavailable, redirected, unmarked and mismatched responses or invalid links', async () => {
  const replies = [
    {error: true},
    {response: {ok: false}},
    {response: {redirected: true}},
    {response: {url: 'https://other.test/'}},
    {group: null},
    {group: '18'},
    {entries: [entry(9), entry(8, 'https://other.test/chess/group/17/shared-games/8/')]},
    {entries: [entry(9, '/chess/group/18/shared-games/9/')]},
    {entries: [entry(9, listUrl + '9/withdraw/')]},
  ];
  for (const reply of replies) {
    const {items, status, link} = await loadPreview(reply);
    assert.equal(items.children.length, 0);
    assert.equal(status.textContent, 'unavailable');
    assert.equal(link.href, listUrl);
  }
});
