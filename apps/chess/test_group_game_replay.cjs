const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const test = require('node:test');
const {runInNewContext} = require('node:vm');

// spectra-scenario: group-shared-games / Replay a shared game
test('replay navigates in both directions and clamps to the recorded positions', () => {
  const cells = Array.from({length: 64}, () => {
    const piece = {};
    return {dataset: {coordinate: 'a1'}, querySelector: () => piece, setAttribute() {}, piece};
  });
  const actions = ['first', 'previous', 'next', 'last'].map(replayStep => ({
    dataset: {replayStep},
    addEventListener(_name, callback) { this.click = callback; },
  }));
  const elements = {
    'replay-data': {textContent: JSON.stringify({
      positions: [
        {fen: '8/8/8/8/8/8/P7/8', move: ''},
        {fen: '8/8/8/8/8/P7/8/8', move: '1. a3'},
        {fen: '8/8/8/8/P7/8/8/8', move: '2. a4'},
      ],
      symbols: {p: '♟'},
      names: {p: '兵'},
    })},
    'replay-board': {querySelectorAll: () => cells},
    'replay-controls': {querySelectorAll: () => actions, hidden: true},
    'replay-position': {},
  };
  const [first, previous, next, last] = actions;
  const status = elements['replay-position'];
  const script = readFileSync(join(__dirname, 'static/chess/js/group_game_replay.js'), 'utf8');
  runInNewContext(script, {document: {getElementById: id => elements[id]}});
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
