const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const test = require('node:test');
const {runInNewContext} = require('node:vm');

const script = readFileSync(join(__dirname, 'static/chess/js/room_list.js'), 'utf8');

// spectra-scenario: ajax-list-data / List changes during navigation
test('a delayed group room response cannot replace the current page', async () => {
  const items = {setAttribute() {}, replaceChildren() { this.children = []; }, append(item) { this.children.push(item); }};
  const elements = new Map([['[data-items]', items]]);
  function querySelector(selector) {
    if (selector === '[data-search]') return null;
    if (!elements.has(selector)) elements.set(selector, {addEventListener() {}});
    return elements.get(selector);
  }
  const root = {dataset: {url: '/chess/api/groups/1/rooms/', group: '1'}, querySelector, addEventListener() {}};
  const requests = [];
  const document = {
    querySelector: () => root,
    createElement: () => ({append(...children) { this.children = children; }}),
  };
  const location = new URL('https://example.com/chess/group/1/');
  let onNavigate;
  runInNewContext(script, {
    URL, URLSearchParams, document, location,
    addEventListener: (event, listener) => { if (event === 'popstate') onNavigate = listener; },
    fetch: url => new Promise(resolve => requests.push({url, resolve})),
  });
  location.search = '?page=2';
  onNavigate();
  assert.deepEqual(requests.map(request => request.url.searchParams.get('page')), ['1', '2']);

  const reply = (page, name) => ({
    ok: true,
    json: async () => ({page, total_pages: 2, total: 6, items: [{name, code: name, detail_url: '/room/'}]}),
  });
  requests[1].resolve(reply(2, 'Current room'));
  await new Promise(setImmediate);
  assert.equal(items.children[0].children[0].textContent, 'Current room');
  requests[0].resolve(reply(1, 'Older room'));
  await new Promise(setImmediate);
  assert.deepEqual(items.children.map(item => item.children[0].textContent), ['Current room']);
  assert.equal(elements.get('[data-page-label]').textContent, '第 2 / 2 頁');
});
