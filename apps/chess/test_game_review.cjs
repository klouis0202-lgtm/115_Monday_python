const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const test = require('node:test');
const {runInNewContext} = require('node:vm');

const script = readFileSync(join(__dirname, 'static/chess/js/game_review.js'), 'utf8');

function openFinishedGame(gameId, storage, previousState = null, notice = null) {
  const elements = new Map();
  const review = {
    dataset: {url: `/chess/games/${gameId}/review/`, perspective: 'white'},
    open: false,
    querySelector() { return {value: 'test-token'}; },
    showModal() { this.open = true; },
  };
  for (const id of ['game-review', 'open-game-review', 'review-retry', 'review-chart']) {
    const listeners = {};
    const element = id === 'game-review' ? review : {};
    element.addEventListener = (name, listener) => { listeners[name] = listener; };
    element.click = () => listeners.click();
    elements.set(id, element);
  }
  const history = {
    state: previousState,
    replaceState(state) { this.state = state; },
  };
  runInNewContext(script, {
    document: {getElementById: id => id === 'move-notice' ? notice : elements.get(id) ?? {}},
    fetch: () => new Promise(() => {}),
    clearTimeout,
    history,
    sessionStorage: storage,
    ResizeObserver: class { observe() {} },
    window: {addEventListener() {}},
  });
  return {review, history, openButton: elements.get('open-game-review')};
}

function tabStorage() {
  const values = new Map();
  return {getItem: key => values.get(key), setItem: (key, value) => values.set(key, value)};
}

test('first opening of a finished game recovers a missed terminal transition', () => {
  const storage = tabStorage();
  assert.equal(openFinishedGame(20, storage).review.open, true);
  const revisit = openFinishedGame(20, storage);
  assert.equal(revisit.review.open, false);
  revisit.openButton.click();
  assert.equal(revisit.review.open, true);
  assert.equal(openFinishedGame(21, storage).review.open, true);
});

test('a terminal transition opens the dialog and consumes its history marker', () => {
  const storage = tabStorage();
  openFinishedGame(20, storage);
  const {review, history} = openFinishedGame(20, storage, {openGameReview: true, otherState: 'keep'});
  assert.equal(review.open, true);
  assert.equal(history.state.openGameReview, undefined);
  assert.equal(history.state.otherState, 'keep');
  assert.equal(openFinishedGame(20, storage, history.state).review.open, false);
});

test('automatic review waits until the checkmate notice closes', () => {
  const notice = new EventTarget();
  notice.dataset = {kind: 'checkmate'};
  const {review, history} = openFinishedGame(20, tabStorage(), {openGameReview: true}, notice);
  assert.equal(review.open, false);
  delete notice.dataset.kind;
  notice.dispatchEvent(new Event('move-notice-closed'));
  assert.equal(review.open, true);
  assert.equal(history.state.openGameReview, undefined);
});

test('reloading does not reopen the dialog when session storage is unavailable', () => {
  const denied = () => { throw new Error('storage unavailable'); };
  const storage = {getItem: denied, setItem: denied};
  const {review, history} = openFinishedGame(20, storage);
  assert.equal(review.open, true);
  assert.equal(openFinishedGame(20, storage, history.state).review.open, false);
});
