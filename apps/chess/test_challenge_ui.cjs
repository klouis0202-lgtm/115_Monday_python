const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const test = require('node:test');
const {runInNewContext} = require('node:vm');

function element(extra = {}) {
  return {
    events: {}, dataset: {}, style: {}, attributes: {}, tabIndex: -1,
    addEventListener(name, listener) { this.events[name] = listener; },
    setAttribute(name, value) { this.attributes[name] = value; },
    classList: {toggle() {}},
    focus() { this.focused = true; },
    ...extra,
  };
}

function challengePage(legalMoves, replies = []) {
  const cells = Array.from({length: 64}, (_, index) =>
    element({dataset: {coordinate: `${'abcdefgh'[index % 8]}${8 - Math.floor(index / 8)}`}}));
  const elements = {
    'challenge-legal-moves': {textContent: JSON.stringify(legalMoves)},
    'challenge-board': element({querySelectorAll: () => cells}),
    'challenge-submit': element({action: '/answer', dataset: {next: '/play'}}),
    'challenge-uci': element({value: ''}),
    'challenge-confirm': element({disabled: true}),
    'challenge-status': element(),
    'challenge-promotion': element({hidden: true}),
    'challenge-promotion-piece': element({value: '', options: ['','q','r','b','n'].map(value => ({value}))}),
  };
  const posts = [];
  const navigations = [];
  const script = readFileSync(join(__dirname, 'static/chess/js/challenge.js'), 'utf8');
  runInNewContext(script, {
    document: {getElementById: id => elements[id]},
    window: {location: {assign: url => navigations.push(url), reload() { navigations.push('reload'); }}},
    FormData: class {
      constructor(form) { this.move = elements['challenge-uci'].value; }
    },
    async fetch(url, {body}) {
      posts.push([url, body.move]);
      const [ok, payload] = replies.shift();
      return {ok, json: async () => payload};
    },
  });
  return {
    elements, posts, navigations, cells,
    press(square) { cells.find(cell => cell.dataset.coordinate === square).events.click(); },
    submit() { return elements['challenge-submit'].events.submit({preventDefault() {}}); },
  };
}

// spectra-scenario: blind-chess-challenges / Invalid and repeated moves leave the submission consistent
test('invalid destinations leave the origin available and a server refusal permits retry', async () => {
  const page = challengePage(['e2e4'], [[false, {error: 'illegal_move'}], [true, {accepted: true}]]);
  await page.submit();
  assert.deepEqual(page.posts, []);
  page.press('e2');
  page.press('e5');
  assert.equal(page.elements['challenge-confirm'].disabled, true);
  page.press('e4');
  assert.equal(page.elements['challenge-confirm'].disabled, false);
  assert.deepEqual(page.posts, [], 'the board selection sends no answer until confirmation');
  await page.submit();
  assert.deepEqual(page.posts, [['/answer', 'e2e4']]);
  assert.equal(page.elements['challenge-confirm'].disabled, false);
  await page.submit();
  assert.deepEqual(page.navigations, ['/play']);
  assert.equal(page.elements['challenge-confirm'].disabled, true);
  await page.submit();
  assert.equal(page.posts.length, 2, 'an accepted answer stays locked while navigating');
});

test('promotion needs an explicit piece and posts the selected legal UCI suffix', async () => {
  const page = challengePage(['a7a8q', 'a7a8n'], [[true, {accepted: true}]]);
  page.press('a7');
  page.press('a8');
  const promotion = page.elements['challenge-promotion-piece'];
  assert.equal(page.elements['challenge-promotion'].hidden, false);
  assert.equal(promotion.options.find(option => option.value === 'b').disabled, true);
  assert.equal(page.elements['challenge-confirm'].disabled, true);
  promotion.value = 'n';
  promotion.events.change();
  await page.submit();
  assert.deepEqual(page.posts, [['/answer', 'a7a8n']]);
});

test('arrow movement follows visual ranks without wrapping at the board edge', () => {
  const {cells} = challengePage(['h7h6']);
  const press = (cell, key) => cell.events.keydown({key, preventDefault() {}});
  press(cells[0], 'ArrowRight');
  assert.equal(cells[1].focused, true);
  press(cells[1], 'ArrowDown');
  assert.equal(cells[9].focused, true);
  press(cells[8], 'ArrowLeft');
  assert.equal(cells[7].focused, undefined);
});
