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

function openGame(mode, respond, startEngine = () => new Promise(() => {}), position = {}) {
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
    if (!elements.has(id)) elements.set(id, element({hidden: true, classList: {toggle() {}}}));
    return elements.get(id);
  }
  runInNewContext(script, {
    document: {getElementById: find, querySelector: () => ({value: 'token'}), createElement: () => element()},
    window,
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

// spectra-scenario: stockfish-position-analysis / Open a computer game on the player's turn
test('a computer game displays the single analysis result on the player turn', async () => {
  const game = openGame('computer', () => success({fen: 'starting-position', san: 'e4', centipawn: 18}), ready);
  await flush();
  assert.equal(game.find('analysis-result').hidden, false);
  assert.equal(game.find('analysis-move').textContent, 'e4');
  assert.equal(game.find('analysis-score').textContent, '+0.18');
});
