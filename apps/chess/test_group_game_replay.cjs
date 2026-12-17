const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const test = require('node:test');
const {runInNewContext} = require('node:vm');

function replayPage(orientation = 'white', initialPly = 0, record = {}) {
  const cells = Array.from({length: 64}, () => {
    const piece = {};
    return {dataset: {coordinate: 'a1'}, querySelector: () => piece, setAttribute() {}, piece};
  });
  cells.forEach((cell, index) => {
    cell.dataset.coordinate = `${'abcdefgh'[index % 8]}${8 - Math.floor(index / 8)}`;
  });
  if (orientation === 'black') cells.reverse();
  const actions = ['first', 'previous', 'next', 'last'].map(replayStep => ({
    dataset: {replayStep},
    addEventListener(_name, callback) { this.click = callback; },
  }));
  const elements = {
    'replay-data': {textContent: JSON.stringify({
      initialPly,
      positions: [
        {fen: '8/8/8/8/8/8/P7/8', move: ''},
        {fen: '8/8/8/8/8/P7/8/8', move: '1. a3'},
        {fen: '8/8/8/8/P7/8/8/8', move: '2. a4'},
      ],
      symbols: {p: '♟'},
      names: {p: '兵'},
      ...record,
    })},
    'replay-board': Object.assign(new EventTarget(), {dataset: {}, querySelectorAll: () => cells, scrollIntoView() {}}),
    'replay-controls': {querySelectorAll: () => actions, hidden: true},
    'replay-position': {focus() { elements.activeElement = this; }},
  };
  const event = {
    dataset: {replayPly: '2'},
    addEventListener(_name, callback) { this.click = callback; },
    setAttribute(name, value) { this[name] = value; },
  };
  elements['replay-events'] = {querySelectorAll: () => [event]};
  const [first, previous, next, last] = actions;
  const status = elements['replay-position'];
  const script = readFileSync(join(__dirname, 'static/chess/js/group_game_replay.js'), 'utf8');
  runInNewContext(script, {document: {getElementById: id => elements[id]}});
  return {cells, first, previous, next, last, status, elements, event};
}

// spectra-scenario: group-shared-games / Replay a shared game
// spectra-scenario: chess-post-game-replay / Open a finished game and step through its moves
test('replay navigates in both directions and clamps to the recorded positions', () => {
  const {cells, first, previous, next, last, status, elements} = replayPage();
  assert.equal(elements['replay-controls'].hidden, false);
  assert.equal(first.disabled, true);
  assert.equal(cells[48].piece.textContent, '♟');
  next.click();
  assert.match(status.textContent, /1\. a3/);
  assert.equal(cells[40].piece.textContent, '♟');
  assert.equal(cells[48].piece.textContent, '');
  last.click();
  assert.match(status.textContent, /2\. a4/);
  assert.equal(next.disabled, true);
  assert.equal(cells[32].piece.textContent, '♟');
  previous.click();
  assert.match(status.textContent, /1\. a3/);
  first.click();
  assert.equal(previous.disabled, true);
  assert.equal(cells[48].piece.textContent, '♟');
});

const reviewScript = readFileSync(join(__dirname, 'static/chess/js/game_review.js'), 'utf8');
const opening = {
  positions: [
    {fen: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR', move: ''},
    {fen: 'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR', move: '1. e4'},
    {fen: 'rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR', move: '1… e5'},
    {fen: 'rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R', move: '2. Nf3'},
    {fen: 'r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R', move: '2… Nc6'},
  ],
  symbols: {n: '♞', p: '♟'},
  names: {n: '馬', p: '兵'},
};

function reviewElement(tagName) {
  return Object.assign(new EventTarget(), {
    tagName, children: [], clientWidth: 340,
    click() { this.dispatchEvent(new Event('click')); },
    append(...children) { this.children.push(...children); },
    replaceChildren(...children) { this.children = children; },
    setAttribute(name, value) { this[name] = String(value); },
  });
}

async function loadSharedReview(elements, keyMoves, state = 'complete') {
  const createElement = tagName => reviewElement(tagName);
  const review = Object.assign(createElement('dialog'), {
    dataset: {url: '/chess/group/7/shared-games/13/review/', readonly: 'true', perspective: 'white'},
    open: false,
    querySelector() { return null; },
    showModal() { this.open = true; },
    close() {
      this.open = false;
      queueMicrotask(() => this.dispatchEvent(new Event('close')));
    },
  });
  const opener = Object.assign(createElement('button'), {
    focus() { elements.activeElement = this; },
  });
  elements['game-review'] = review;
  elements['open-game-review'] = opener;
  const requests = [];
  const document = {
    getElementById(id) {
      if (id === 'replay-board' || id === 'review-retry') return elements[id] ?? null;
      return elements[id] ??= createElement();
    },
    createElement,
    createElementNS: (_namespace, name) => createElement(name),
  };
  runInNewContext(reviewScript, {
    document,
    CustomEvent,
    fetch(url, {method}) {
      requests.push({url, method});
      return Promise.resolve({
        ok: true,
        json: async () => ({state, points: [], key_moves: keyMoves}),
      });
    },
    clearTimeout,
    setTimeout() {},
    ResizeObserver: class { observe() {} },
    window: new EventTarget(),
  });
  await new Promise(resolve => setImmediate(resolve));
  opener.click();
  await new Promise(resolve => setImmediate(resolve));
  const titles = elements['review-key-moves'].children.map(entry => entry.children[0]);
  return {review, titles, requests};
}

const knightMove = {index: 3, round: 2, side: 'white', san: 'Nf3', kind: 'blunder', fact: '分析文字'};

// spectra-scenario: group-shared-games / A group member jumps from analysis to a position
// spectra-scenario: group-shared-games / A group member jumps from analysis to a position / Jump to White's second move
test('a shared review key move closes the dialog and focuses the resulting board position', async () => {
  const page = replayPage('white', 0, opening);
  page.event.dataset.replayPly = '3';
  const {review, titles, requests} = await loadSharedReview(page.elements, [knightMove]);
  const [title] = titles;
  const pieceAt = coordinate => page.cells.find(cell => cell.dataset.coordinate === coordinate).piece.textContent;

  assert.equal(review.open, true);
  assert.equal(title.tagName, 'button');
  title.click();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(review.open, false);
  assert.equal(page.elements.activeElement, page.status);
  assert.match(page.status.textContent, /2\. Nf3/);
  assert.equal(page.event['aria-current'], 'step');
  assert.equal(pieceAt('f3'), '♞');
  assert.equal(pieceAt('g1'), '');
  page.previous.click();
  assert.match(page.status.textContent, /1… e5/);
  assert.equal(pieceAt('g1'), '♞');
  assert.equal(pieceAt('f3'), '');
  page.next.click();
  assert.equal(pieceAt('f3'), '♞');
  assert.ok(requests.length > 0);
  assert.ok(requests.every(request => request.method === 'GET' && request.url.endsWith('/review/')));
});

// spectra-scenario: group-shared-games / A review contains an unavailable position
test('a missing replay or an invalid key move index leaves a readable, non-actionable entry', async () => {
  const {titles: unavailable} = await loadSharedReview({}, [knightMove]);
  assert.equal(unavailable[0].tagName, 'strong');
  assert.match(unavailable[0].textContent, /Nf3/);

  const page = replayPage('white', 2, opening);
  const {titles} = await loadSharedReview(page.elements,
    [0, -1, 5, 2.5, '3', undefined].map(index => ({...knightMove, index})));
  assert.ok(titles.every(title => title.tagName === 'strong'));
  assert.match(page.status.textContent, /1… e5/);
});

// spectra-scenario: group-shared-games / Analysis is unavailable
test('unavailable analysis reports its state and leaves shared replay navigation available', async () => {
  for (const state of ['idle', 'queued', 'running', 'disabled', 'retry']) {
    const page = replayPage();
    const {requests} = await loadSharedReview(page.elements, [], state);
    const status = page.elements['review-status'];
    assert.equal(status.hidden, false, state);
    assert.ok(status.textContent, state);
    assert.ok(requests.every(request => request.method === 'GET'), state);
    page.next.click();
    assert.match(page.status.textContent, /1\. a3/);
  }
});

test('the saved black viewpoint still places pieces on the recorded coordinates', () => {
  const {cells, next} = replayPage('black');
  assert.equal(cells[0].dataset.coordinate, 'h1');
  const pieceAt = coordinate => cells.find(cell => cell.dataset.coordinate === coordinate).piece.textContent;
  assert.equal(pieceAt('a2'), '♟');
  next.click();
  assert.equal(pieceAt('a2'), '');
  assert.equal(pieceAt('a3'), '♟');
});

// spectra-scenario: chess-post-game-replay / The rules-based summary identifies recorded events
// spectra-scenario: group-shared-games / Jump to a recorded capture while analysis is unavailable
test('selecting a recorded event jumps to its resulting position', () => {
  const {event, cells, previous, status} = replayPage();
  assert.equal(event.disabled, false);
  event.click();
  assert.equal(event['aria-current'], 'step');
  assert.match(status.textContent, /2\. a4/);
  assert.equal(cells[32].piece.textContent, '♟');
  previous.click();
  assert.equal(event['aria-current'], 'false');
});

// spectra-scenario: chess-post-game-replay / A replay opens at the selected event
test('an event link opens at its ply and keeps the navigation working', () => {
  const {cells, previous, next, status, event} = replayPage('white', 2);
  assert.equal(cells[32].piece.textContent, '♟');
  assert.equal(event['aria-current'], 'step');
  assert.equal(next.disabled, true);
  previous.click();
  assert.match(status.textContent, /1\. a3/);
  assert.equal(cells[40].piece.textContent, '♟');
  assert.equal(next.disabled, false);
});
