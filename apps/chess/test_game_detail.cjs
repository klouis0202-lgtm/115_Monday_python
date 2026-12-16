const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const test = require('node:test');
const {runInNewContext} = require('node:vm');

const script = readFileSync(join(__dirname, 'static/chess/js/game_detail.js'), 'utf8');

function element(properties = {}) {
  const attributes = new Map();
  const listeners = new Map();
  return {
    dataset: {},
    addEventListener(name, callback) { listeners.set(name, callback); },
    emit(name, event) { return listeners.get(name)?.(event); },
    setAttribute(name, value) { attributes.set(name, value); },
    getAttribute(name) { return attributes.get(name); },
    ...properties,
  };
}

function openGame(mode, respond, startEngine = () => new Promise(() => {})) {
  const square = (coordinate, piece = '') => element({
    dataset: {coordinate},
    querySelector: () => ({textContent: piece}),
  });
  const squares = [square('e2', '♟'), square('e5'), square('e4')];
  const board = element({
    dataset: {
      gameMode: mode, gameStatus: 'ongoing', moveUrl: '/move', fen: 'starting-position',
      orientation: 'white', playerColor: 'white',
      ...(mode !== 'manual' && {engineStart: '/engine/start'}),
    },
    contains: cell => squares.includes(cell),
    children: squares,
    appendChild() {},
  });
  const elements = new Map([['chess-board', board]]);
  const engineElements = /^(engine-|analysis-)/;
  const requests = [];
  const window = element();
  let reloads = 0;
  function find(id) {
    if (mode === 'manual' && engineElements.test(id)) return null;
    if (!elements.has(id)) elements.set(id, element({classList: {toggle() {}}}));
    return elements.get(id);
  }
  runInNewContext(script, {
    document: {getElementById: find, querySelector: () => ({value: 'token'})},
    window,
    history: {},
    location: {reload() { reloads++; }},
    fetch(url, options) {
      requests.push({url, options});
      return url === '/engine/start' ? startEngine() : Promise.resolve(respond(url, options));
    },
  });
  return {
    board, find, requests, window, reloads: () => reloads,
    click(coordinate) {
      return board.emit('click', {target: {closest: () => squares.find(cell => cell.dataset.coordinate === coordinate)}});
    },
  };
}

// spectra-scenario: two-sided-chess-play / Finish and review a game with Stockfish unavailable
test('manual game boots, flips, moves and leaves without any engine request', async () => {
  const game = openGame('manual', () => ({ok: true, json: async () => ({status: 'ongoing'})}));
  assert.equal(game.find('flip-board').hidden, false);
  game.find('flip-board').emit('click');
  assert.equal(game.board.dataset.orientation, 'black');
  await game.click('e2');
  await game.click('e4');
  game.window.emit('pagehide');
  assert.equal(game.reloads(), 1);
  assert.deepEqual(game.requests.map(({url}) => url), ['/move']);
});

test('the two existing modes still request an engine', () => {
  for (const mode of ['both', 'computer']) {
    assert.deepEqual(openGame(mode).requests.map(({url}) => url), ['/engine/start']);
  }
});

// spectra-scenario: two-sided-chess-play / Engine cannot start
test('an engine startup failure shows retry and does not block legal manual moves', async () => {
  const game = openGame(
    'both',
    () => ({ok: true, json: async () => ({status: 'ongoing'})}),
    async () => ({ok: false}),
  );
  await new Promise(resolve => setImmediate(resolve));
  assert.match(game.find('engine-status').textContent, /Stockfish 啟動失敗/);
  assert.equal(game.find('engine-retry').hidden, false);
  await game.click('e2');
  await game.click('e4');
  assert.equal(game.reloads(), 1);
});

// spectra-scenario: two-sided-chess-play / Illegal or stale move
// spectra-scenario: two-sided-chess-play / Illegal or stale move / An illegal opening move in each mode
test('all modes show a separate warning for e2 to e5 and allow a legal retry', async () => {
  for (const mode of ['both', 'computer', 'manual']) {
    const game = openGame(mode, (_url, options) => {
      const {move} = JSON.parse(options.body);
      return move === 'e2e5'
        ? {ok: false, json: async () => ({error: 'invalid_move'})}
        : {ok: true, json: async () => ({status: 'ongoing'})};
    });
    await game.click('e2');
    const coordinateMessage = game.find('selection').textContent;
    await game.click('e5');
    assert.match(game.find('move-warning').textContent, /不符合西洋棋規則/);
    assert.equal(game.find('selection').textContent, coordinateMessage);
    assert.equal(game.reloads(), 0);
    await game.click('e2');
    await game.click('e4');
    assert.equal(game.find('move-warning').textContent, '');
    assert.equal(game.reloads(), 1);
  }
});

test('stale position and computer turn have different warnings', async () => {
  for (const [code, message] of [['stale_position', /局面已變更/], ['wrong_turn', /輪到電腦/]]) {
    const game = openGame('computer', () => ({ok: false, json: async () => ({error: code})}));
    await game.click('e2');
    await game.click('e5');
    assert.match(game.find('move-warning').textContent, message);
    assert.equal(game.reloads(), 0);
  }
});
