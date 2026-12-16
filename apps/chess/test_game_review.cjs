const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const test = require('node:test');
const {runInNewContext} = require('node:vm');

const script = readFileSync(join(__dirname, 'static/chess/js/game_review.js'), 'utf8');

function element(tagName) {
  const attributes = new Map();
  const listeners = new Map();
  return {
    tagName,
    children: [],
    clientWidth: 340,
    addEventListener(name, listener) { listeners.set(name, listener); },
    click() { listeners.get('click')(); },
    setAttribute(name, value) { attributes.set(name, String(value)); },
    getAttribute(name) { return attributes.get(name); },
    append(...children) { this.children.push(...children); },
    replaceChildren(...children) { this.children = children; },
  };
}

function openFinishedGame(gameId, storage, previousState = null, notice = null, transport = {}, readOnly = false, replayUrl) {
  const elements = new Map();
  const review = {
    ...element('dialog'),
    dataset: {url: `/chess/games/${gameId}/review/`, perspective: 'white', readonly: String(readOnly), replayUrl},
    open: false,
    querySelector() { return {value: 'test-token'}; },
    showModal() { this.open = true; },
    close() { this.open = false; },
  };
  elements.set('game-review', review);
  function getElementById(id) {
    if (id === 'move-notice') return notice;
    if (readOnly && id === 'review-retry') return null;
    if (!elements.has(id)) elements.set(id, element());
    return elements.get(id);
  }
  const history = {
    state: previousState,
    replaceState(state) { this.state = state; },
  };
  runInNewContext(script, {
    document: {getElementById, createElement: element, createElementNS: (_namespace, name) => element(name)},
    fetch: () => new Promise(() => {}),
    clearTimeout,
    history,
    sessionStorage: storage,
    ResizeObserver: class { observe() {} },
    window: {addEventListener() {}},
    ...transport,
  });
  return {review, history, openButton: elements.get('open-game-review'), getElementById};
}

function tabStorage() {
  const values = new Map();
  return {getItem: key => values.get(key), setItem: (key, value) => values.set(key, value)};
}

// spectra-scenario: post-game-computer-review / First visit to a finished game recovers a missed transition
// spectra-scenario: post-game-computer-review / Review dialog can be dismissed and reopened
test('first opening of a finished game recovers a missed terminal transition', () => {
  const storage = tabStorage();
  const firstVisit = openFinishedGame(20, storage);
  assert.equal(firstVisit.review.open, true);
  firstVisit.review.close();
  assert.equal(firstVisit.review.open, false);
  firstVisit.openButton.click();
  assert.equal(firstVisit.review.open, true);
  const revisit = openFinishedGame(20, storage);
  assert.equal(revisit.review.open, false);
  revisit.openButton.click();
  assert.equal(revisit.review.open, true);
  assert.equal(openFinishedGame(21, storage).review.open, true);
});

// spectra-scenario: post-game-computer-review / Read existing analysis through a valid share
// spectra-scenario: post-game-computer-review / Shared analysis is not ready
test('shared review only reads and stops polling if access is lost', async () => {
  const requests = [];
  let poll;
  const page = openFinishedGame(20, tabStorage(), null, null, {
    fetch: (_url, {method}) => new Promise(resolve => requests.push({method, resolve})),
    setTimeout(callback) { poll = callback; },
    clearTimeout() { poll = undefined; },
  }, true);
  async function respond(state, points = []) {
    assert.equal(requests.length, 1);
    const request = requests.shift();
    assert.equal(request.method, 'GET');
    request.resolve(state
      ? {ok: true, json: async () => ({state, points, key_moves: []})}
      : {ok: false, status: 404});
    await new Promise(resolve => setImmediate(resolve));
  }
  assert.equal(page.review.open, false);
  await respond('retry', [{kind: 'cp', cp: 30}]);
  assert.equal(requests.length, 0);
  assert.equal(page.getElementById('review-figure').hidden, false);
  page.openButton.click();
  await respond('running', [{kind: 'cp', cp: 30}]);
  poll();
  await respond(null);
  assert.equal(requests.length, 0);
  assert.equal(poll, undefined);
  assert.equal(page.getElementById('review-figure').hidden, true);
});

// spectra-scenario: post-game-computer-review / A completed game opens its review automatically
// spectra-scenario: post-game-computer-review / A completed game opens its review automatically / Endings that open the dialog
test('a terminal transition opens the dialog and consumes its history marker', () => {
  const storage = tabStorage();
  openFinishedGame(20, storage);
  const {review, history} = openFinishedGame(20, storage, {openGameReview: true, otherState: 'keep'});
  assert.equal(review.open, true);
  assert.equal(history.state.openGameReview, undefined);
  assert.equal(history.state.otherState, 'keep');
  assert.equal(openFinishedGame(20, storage, history.state).review.open, false);
});

// spectra-scenario: post-game-computer-review / A completed game opens its review automatically
// spectra-scenario: post-game-computer-review / A completed game opens its review automatically / Endings that open the dialog
test('automatic review waits until the checkmate notice closes', () => {
  for (const [color, result] of [['white', '1-0'], ['black', '0-1']]) {
    const notice = new EventTarget();
    notice.dataset = {kind: 'checkmate', color};
    const storage = tabStorage();
    const {review, history} = openFinishedGame(20, storage, {openGameReview: true, result}, notice);
    assert.equal(review.open, false);
    delete notice.dataset.kind;
    notice.dispatchEvent(new Event('move-notice-closed'));
    assert.equal(review.open, true);
    assert.equal(history.state.openGameReview, undefined);
    assert.equal(openFinishedGame(20, storage, history.state).review.open, false);
  }
});

test('reloading does not reopen the dialog when session storage is unavailable', () => {
  const denied = () => { throw new Error('storage unavailable'); };
  const storage = {getItem: denied, setItem: denied};
  const {review, history} = openFinishedGame(20, storage);
  assert.equal(review.open, true);
  assert.equal(openFinishedGame(20, storage, history.state).review.open, false);
});

function reviewRequests(replayUrl) {
  const pending = [];
  let poll;
  const {getElementById} = openFinishedGame(20, tabStorage(), null, null, {
    fetch: (_url, {method}) => new Promise(resolve => pending.push({method, resolve})),
    setTimeout(callback) { poll = callback; },
    clearTimeout() { poll = undefined; },
  }, false, replayUrl);
  return {
    getElementById,
    poll() { poll(); },
    async respond(method, state, points, keyMoves = []) {
      const request = pending.shift();
      assert.equal(request?.method, method);
      request.resolve({ok: true, json: async () => ({state, points, key_moves: keyMoves})});
      await new Promise(resolve => setImmediate(resolve));
    },
  };
}

// spectra-scenario: post-game-computer-review / Review finishes while the dialog is open
test('a saved White-perspective chart stays visible while key moves for both sides are added', async () => {
  const review = reviewRequests();
  const chart = review.getElementById('review-chart');
  const figure = review.getElementById('review-figure');
  const section = review.getElementById('review-key-section');
  const empty = review.getElementById('review-empty');
  const moves = review.getElementById('review-key-moves');
  const points = [0, -180, 240, 230].map(cp => ({kind: 'cp', cp}));

  await review.respond('GET', 'retry', points);
  assert.equal(figure.hidden, false);
  assert.equal(section.hidden, true);
  const curve = chart.children.find(node => node.tagName === 'path').getAttribute('d');
  assert.match(curve, /^M[^ ]+ L[^ ]+ L[^ ]+ L[^ ]+$/);

  await review.respond('POST', 'queued', points);
  assert.equal(figure.hidden, false);
  assert.equal(section.hidden, true);
  assert.equal(chart.children.find(node => node.tagName === 'path').getAttribute('d'), curve);

  review.poll();
  await review.respond('GET', 'running', points);
  assert.equal(figure.hidden, false);
  assert.equal(section.hidden, true);
  assert.equal(chart.children.find(node => node.tagName === 'path').getAttribute('d'), curve);

  review.poll();
  await review.respond('GET', 'complete', points, [
    {index: 1, round: 1, side: 'white', san: 'f3', kind: 'blunder', fact: '白方走 f3。'},
    {index: 2, round: 1, side: 'black', san: 'a6', kind: 'blunder', fact: '黑方走 a6。',
      engine_comment: '若改下 e5，評估為均勢。'},
  ]);
  assert.equal(section.hidden, false);
  assert.equal(empty.hidden, true);
  assert.equal(chart.children.find(node => node.tagName === 'path').getAttribute('d'), curve);
  assert.deepEqual(Array.from(moves.children, move => move.children[0].textContent), [
    '1. f3 · 白方 · 重大失誤', '1… a6 · 黑方 · 重大失誤',
  ]);
  assert.equal(moves.children[1].children[2].textContent, 'Stockfish 判讀：若改下 e5，評估為均勢。');
  const markers = chart.children.filter(node => node.tagName === 'a');
  assert.deepEqual(markers.map(node => node.getAttribute('href')),
    Array.from(moves.children, move => `#${move.id}`));
  assert.match(markers[0].getAttribute('aria-label'), /-1\.80/);
  assert.match(markers[1].getAttribute('aria-label'), /\+2\.40/);
});

// spectra-scenario: post-game-computer-review / All modes link key moves to replay positions
test('a key move opens the recorded replay position while its chart marker still points to the entry', async () => {
  const review = reviewRequests('/chess/games/20/replay/');
  const points = [0, 25].map(cp => ({kind: 'cp', cp}));
  await review.respond('GET', 'complete', points,
    [{index: 1, round: 1, side: 'white', san: 'e4', kind: 'blunder', fact: '範例'}]);
  const [entry] = review.getElementById('review-key-moves').children;
  assert.equal(entry.children[0].tagName, 'a');
  assert.equal(entry.children[0].getAttribute('href'), '/chess/games/20/replay/?ply=1#replay-board');
  const marker = review.getElementById('review-chart').children.find(node => node.tagName === 'a');
  assert.equal(marker.getAttribute('href'), '#review-move-1');
});

test('the review shows an empty key-move message only after analysis completes', async () => {
  const review = reviewRequests();
  const section = review.getElementById('review-key-section');
  const empty = review.getElementById('review-empty');
  const points = [{kind: 'cp', cp: 20}];

  await review.respond('GET', 'running', points);
  assert.equal(section.hidden, true);

  review.poll();
  await review.respond('GET', 'complete', points);
  assert.equal(section.hidden, false);
  assert.equal(empty.hidden, false);
  assert.equal(review.getElementById('review-figure').hidden, false);
  assert.deepEqual(review.getElementById('review-key-moves').children, []);
  assert.equal(review.getElementById('review-chart').children.some(node => node.tagName === 'a'), false);
});
