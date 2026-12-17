(() => {
  const data = document.getElementById('replay-data');
  if (!data) return;

  const {positions, symbols, names, initialPly} = JSON.parse(data.textContent);
  const board = document.getElementById('replay-board');
  const cells = board.querySelectorAll('[data-coordinate]');
  const controls = document.getElementById('replay-controls');
  const buttons = controls.querySelectorAll('[data-replay-step]');
  const events = document.getElementById('replay-events')?.querySelectorAll('[data-replay-ply]') ?? [];
  const status = document.getElementById('replay-position');
  const last = positions.length - 1;
  let index = initialPly ?? 0;

  function render() {
    const {fen, move} = positions[index];
    const pieces = fen.split(' ', 1)[0].replaceAll('/', '').replace(/[1-8]/g, count => '.'.repeat(Number(count)));
    cells.forEach(cell => {
      const [file, rank] = cell.dataset.coordinate;
      const code = pieces[(8 - Number(rank)) * 8 + 'abcdefgh'.indexOf(file)];
      const key = code.toLowerCase();
      const color = code === key ? 'black' : 'white';
      const piece = cell.querySelector('.piece');
      piece.className = symbols[key] ? `piece ${color}` : 'piece';
      piece.textContent = symbols[key] ?? '';
      const name = names[key] ? `${color === 'white' ? '白' : '黑'}${names[key]}` : '空格';
      cell.setAttribute('aria-label', `${cell.dataset.coordinate}，${name}`);
    });
    status.textContent = index === 0 ? '起始局面' : `${index} / ${last} · ${move}`;
    buttons.forEach(button => {
      const action = button.dataset.replayStep;
      button.disabled = action === 'first' || action === 'previous' ? index === 0 : index === last;
    });
    events.forEach(button => {
      button.setAttribute('aria-current', Number(button.dataset.replayPly) === index ? 'step' : 'false');
    });
  }

  function showPosition(ply) {
    index = Math.max(0, Math.min(last, ply));
    render();
  }

  board.addEventListener('replay-jump', event => {
    const ply = event.detail;
    if (!Number.isInteger(ply) || ply < 1 || ply > last) return;
    showPosition(ply);
    board.scrollIntoView({block: 'nearest'});
    status.tabIndex = -1;
    status.focus({preventScroll: true});
  });
  board.dataset.replayLastPly = String(last);
  buttons.forEach(button => button.addEventListener('click', () => {
    const target = {first: 0, previous: index - 1, next: index + 1, last};
    showPosition(target[button.dataset.replayStep]);
  }));
  events.forEach(button => {
    button.addEventListener('click', () => {
      showPosition(Number(button.dataset.replayPly));
      board.scrollIntoView({block: 'nearest'});
    });
    button.disabled = false;
  });
  render();
  controls.hidden = false;
})();
