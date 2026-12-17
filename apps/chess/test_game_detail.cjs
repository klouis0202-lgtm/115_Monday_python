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
    children: [],
    append(...children) { this.children.push(...children); },
    replaceChildren(...children) { this.children = children; },
    ...properties,
  };
}

function openGame(mode, respond, startEngine = () => new Promise(() => {}), position = {}, storage = tabStorage()) {
  const square = (coordinate, piece = '') => element({
    dataset: {coordinate},
    querySelector: () => ({textContent: piece}),
  });
  const squares = [square('e2', '♙'), square('e7', '♟'), square('e5'), square('e4')];
  const board = element({
    dataset: {
      gameMode: mode, gameStatus: 'ongoing', moveUrl: '/move', fen: 'starting-position',
      orientation: 'white', playerColor: 'white',
      ...(mode !== 'manual' && {engineStart: '/engine/start', engineAnalysis: '/analysis', engineLease: '/lease'}),
      ...position,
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
    if (id === 'analysis-candidates' && mode !== 'both') return null;
    if (id === 'analysis-toggle' && (mode !== 'computer' || board.dataset.gameStatus !== 'ongoing')) return null;
    if (!elements.has(id)) elements.set(id, element({hidden: true, classList: {toggle() {}}}));
    return elements.get(id);
  }
  runInNewContext(script, {
    document: {getElementById: find, querySelector: () => ({value: 'token'}), createElement: () => element()},
    window,
    sessionStorage: storage,
    history: {replaceState() {}},
    setInterval() {},
    clearInterval() {},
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
// spectra-scenario: stockfish-position-analysis / Open an ongoing manual game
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

const flush = () => new Promise(resolve => setImmediate(resolve));
const success = data => ({ok: true, json: async () => data});
const ready = async () => success({token: 'lease'});

function tabStorage() {
  const values = new Map();
  return {
    getItem: key => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, value),
  };
}

// spectra-scenario: stockfish-position-analysis / Analyze when opening an ongoing game
// spectra-scenario: stockfish-position-analysis / Analyze when opening an ongoing game / Open an existing game after e4
// spectra-scenario: stockfish-position-analysis / Analyze after a move
// spectra-scenario: stockfish-position-analysis / Analyze after a move / Compare Black responses after e4
test('the saved position selects a fresh ranked list for the next turn', async () => {
  const afterE4 = 'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1';
  const afterE5 = 'rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2';
  const black = [
    {san: 'c5', centipawn: 18}, {san: 'e5', centipawn: 25}, {san: 'e6', centipawn: 42},
  ];
  const white = [{san: 'Nf3', centipawn: 12}, {san: 'Bc4', centipawn: -10}, {san: 'Qh5', mate: -3}];
  let completeAnalysis;
  const game = openGame('both', (url, options) => {
    if (url === '/analysis') return new Promise(resolve => { completeAnalysis = resolve; });
    assert.equal(JSON.parse(options.body).move, 'e7e5');
    return success({status: 'ongoing', fen: afterE5});
  }, ready, {fen: afterE4});
  await flush();
  assert.equal(JSON.parse(game.requests[1].options.body).fen, afterE4);
  assert.notEqual(game.find('analysis-status').textContent, game.find('engine-status').textContent);
  assert.equal(game.find('analysis-result').hidden, true);
  completeAnalysis(success({fen: afterE4, candidates: black, move_description: '黑方的兵從 c7 走到 c5。'}));
  await flush();
  assert.equal(game.find('analysis-result').hidden, false);
  const rows = game.find('analysis-candidates').children;
  assert.deepEqual(rows.map(row => row.children.map(cell => cell.textContent)), [
    ['c5', '+0.18'], ['e5', '+0.25'], ['e6', '+0.42'],
  ]);
  assert.equal(rows[0].children[0].children.at(-1).textContent, '黑方的兵從 c7 走到 c5。');
  assert.equal(rows[0].children[0].children.length, 2);
  assert.equal(rows[1].children[0].children.length, 0);
  await game.click('e7');
  await game.click('e5');
  assert.equal(game.reloads(), 1);
  assert.equal(game.find('analysis-candidates').children.length, 0);

  const next = openGame('both', () => success({fen: afterE5, candidates: white}), ready, {fen: afterE5});
  await flush();
  assert.equal(JSON.parse(next.requests[1].options.body).fen, afterE5);
  assert.deepEqual(next.find('analysis-candidates').children.map(row => row.children.map(cell => cell.textContent)), [
    ['Nf3', '+0.12'], ['Bc4', '-0.10'], ['Qh5', '黑方 3 步將殺'],
  ]);
});

// spectra-scenario: stockfish-position-analysis / Pending or unavailable candidates
test('failed and stale analysis leave the panel empty and do not block play', async () => {
  for (const response of [
    {ok: false, json: async () => ({error: 'analysis_unavailable'})},
    success({fen: 'old-position', candidates: [{san: 'd4', centipawn: 20}]}),
  ]) {
    const game = openGame('both', url => url === '/analysis' ? response : success({status: 'ongoing'}), ready);
    await flush();
    assert.equal(game.find('analysis-result').hidden, true);
    assert.deepEqual(game.find('analysis-candidates').children, []);
    assert.equal(game.find('analysis-retry').hidden, false);
    await game.click('e2');
    await game.click('e4');
    assert.equal(game.reloads(), 1);
  }
});

// spectra-scenario: stockfish-position-analysis / Finished game
test('a finished game does not request an engine search', async () => {
  const game = openGame('both', undefined, ready, {gameStatus: 'finished'});
  await flush();
  assert.deepEqual(game.requests, []);
  assert.equal(game.find('analysis-result').hidden, true);
  assert.deepEqual(game.find('analysis-candidates').children, []);
});

// spectra-scenario: stockfish-position-analysis / Open a computer game with advice hidden
test('a computer game boots with advice hidden and accepts a legal player move', async () => {
  const game = openGame('computer', () => success({status: 'ongoing'}), ready);
  await flush();
  assert.equal(game.find('analysis-toggle').hidden, false);
  assert.equal(game.find('analysis-toggle').getAttribute('aria-expanded'), 'false');
  assert.equal(game.find('analysis-panel').hidden, true);
  assert.deepEqual(game.requests.map(({url}) => url), ['/engine/start']);
  await game.click('e2');
  await game.click('e4');
  assert.equal(game.reloads(), 1);
});

// spectra-scenario: stockfish-position-analysis / Toggle advice during the player's turn
test('showing advice requests one move for the saved position and hiding clears it', async () => {
  const explanation = '白方的兵從 e2 走到 e4。';
  const game = openGame('computer', () => success({
    fen: 'starting-position', san: 'e4', centipawn: 18, move_description: explanation,
  }), ready);
  await flush();
  const toggle = game.find('analysis-toggle');
  toggle.emit('click');
  await flush();
  assert.equal(toggle.getAttribute('aria-expanded'), 'true');
  assert.equal(game.find('analysis-panel').hidden, false);
  assert.equal(JSON.parse(game.requests[1].options.body).fen, 'starting-position');
  assert.equal(game.find('analysis-result').hidden, false);
  assert.equal(game.find('analysis-move').textContent, 'e4');
  assert.equal(game.find('analysis-score').textContent, '+0.18');
  assert.equal(game.find('analysis-move-description').textContent, explanation);
  toggle.emit('click');
  assert.equal(toggle.getAttribute('aria-expanded'), 'false');
  assert.equal(game.find('analysis-panel').hidden, true);
  assert.equal(game.find('analysis-result').hidden, true);
  assert.equal(game.find('analysis-move').textContent, '');
  assert.equal(game.find('analysis-score').textContent, '');
  assert.equal(game.find('analysis-move-description').textContent, '');
  assert.equal(game.find('analysis-retry').hidden, true);
  assert.equal(game.find('analysis-status').textContent, '');
  assert.deepEqual(game.requests.map(({url}) => url), ['/engine/start', '/analysis']);
});

// spectra-scenario: stockfish-position-analysis / Toggle advice during the computer's turn
// spectra-scenario: stockfish-position-analysis / Toggle advice during the computer's turn / Enable advice while playing Black
// spectra-scenario: stockfish-position-analysis / Keep independent advice choices per game
test('enabling advice during the computer opening persists only for that game', async () => {
  const storage = tabStorage();
  const afterE4 = 'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1';
  let move;
  const game = openGame('computer', () => new Promise(resolve => { move = resolve; }), ready, {
    computerTurn: 'true', computerMove: '/computer', playerColor: 'black',
  }, storage);
  await flush();
  game.find('analysis-toggle').emit('click');
  assert.equal(game.find('analysis-toggle').getAttribute('aria-expanded'), 'true');
  assert.deepEqual(game.requests.map(({url}) => url), ['/engine/start', '/computer']);
  move(success({status: 'ongoing', fen: afterE4}));
  await flush();
  assert.equal(game.reloads(), 1);

  const next = openGame('computer', () => success({fen: afterE4, san: 'c5', centipawn: 12}), ready, {
    fen: afterE4, playerColor: 'black',
  }, storage);
  await flush();
  assert.equal(next.find('analysis-toggle').getAttribute('aria-expanded'), 'true');
  assert.equal(JSON.parse(next.requests[1].options.body).fen, afterE4);
  assert.equal(next.find('analysis-move').textContent, 'c5');

  const other = openGame('computer', undefined, ready, {engineAnalysis: '/other/analysis'}, storage);
  await flush();
  assert.equal(other.find('analysis-toggle').getAttribute('aria-expanded'), 'false');
  assert.deepEqual(other.requests.map(({url}) => url), ['/engine/start']);
});

test('blocked tab storage allows toggling on the current page and defaults to hidden after reload', async () => {
  const blocked = {
    getItem() { throw new Error('storage blocked'); },
    setItem() { throw new Error('storage blocked'); },
  };
  const game = openGame('computer', () => success({fen: 'starting-position', san: 'e4', centipawn: 18}), ready, {}, blocked);
  await flush();
  game.find('analysis-toggle').emit('click');
  await flush();
  assert.equal(game.find('analysis-result').hidden, false);

  const next = openGame('computer', undefined, ready, {}, blocked);
  await flush();
  assert.equal(next.find('analysis-toggle').getAttribute('aria-expanded'), 'false');
  assert.deepEqual(next.requests.map(({url}) => url), ['/engine/start']);
});

// spectra-scenario: stockfish-position-analysis / An earlier response arrives after hiding or changing position
test('late advice stays cleared when hidden and cannot overwrite a newer result', async () => {
  const complete = [];
  const game = openGame('computer', () => new Promise(resolve => complete.push(resolve)), ready);
  await flush();
  const toggle = game.find('analysis-toggle');
  const result = game.find('analysis-result');
  const status = game.find('analysis-status');
  const retry = game.find('analysis-retry');

  toggle.emit('click');
  assert.notEqual(status.textContent, '');
  toggle.emit('click');
  assert.equal(status.textContent, '');
  complete[0](success({fen: 'starting-position', san: 'e4', centipawn: 20}));
  await flush();
  assert.equal(result.hidden, true);
  assert.equal(status.textContent, '');
  assert.equal(retry.hidden, true);

  toggle.emit('click');
  toggle.emit('click');
  toggle.emit('click');
  complete[2](success({fen: 'starting-position', san: 'd4', centipawn: 18}));
  await flush();
  complete[1]({ok: false, json: async () => ({error: 'analysis_busy'})});
  await flush();
  assert.equal(result.hidden, false);
  assert.equal(game.find('analysis-move').textContent, 'd4');
  assert.equal(status.textContent, '');
  assert.equal(retry.hidden, true);
});

// spectra-scenario: stockfish-position-analysis / An earlier response arrives after hiding or changing position
test('an advice response for the pre-move position is ignored after a player move', async () => {
  let complete;
  const game = openGame('computer', url => url === '/analysis'
    ? new Promise(resolve => { complete = resolve; })
    : success({status: 'ongoing', fen: 'after-e4'}), ready);
  await flush();
  game.find('analysis-toggle').emit('click');
  await game.click('e2');
  await game.click('e4');
  assert.equal(game.reloads(), 1);
  const status = game.find('analysis-status');
  const statusBeforeResponse = status.textContent;
  complete(success({fen: 'starting-position', san: 'd4', centipawn: 18}));
  await flush();
  assert.equal(game.find('analysis-result').hidden, true);
  assert.equal(game.find('analysis-retry').hidden, true);
  assert.equal(status.textContent, statusBeforeResponse);
});

// spectra-scenario: stockfish-position-analysis / Toggle advice during the player's turn
test('a failed visible suggestion can be retried for the current position', async () => {
  const replies = [
    {ok: false, json: async () => ({error: 'analysis_busy'})},
    success({fen: 'starting-position', san: 'e4', centipawn: 18}),
  ];
  const game = openGame('computer', () => replies.shift(), ready);
  await flush();
  game.find('analysis-toggle').emit('click');
  await flush();
  const retry = game.find('analysis-retry');
  assert.equal(retry.hidden, false);
  assert.equal(game.find('analysis-result').hidden, true);
  retry.emit('click');
  await flush();
  assert.equal(retry.hidden, true);
  assert.equal(game.find('analysis-result').hidden, false);
  assert.equal(game.find('analysis-move').textContent, 'e4');
  assert.deepEqual(game.requests.slice(1).map(({options}) => JSON.parse(options.body).fen),
    ['starting-position', 'starting-position']);
});
