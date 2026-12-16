const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const test = require('node:test');
const {runInNewContext} = require('node:vm');

function replayPage(orientation = 'white', initialPly = 0) {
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
    })},
    'replay-board': {querySelectorAll: () => cells, scrollIntoView() {}},
    'replay-controls': {querySelectorAll: () => actions, hidden: true},
    'replay-position': {},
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
