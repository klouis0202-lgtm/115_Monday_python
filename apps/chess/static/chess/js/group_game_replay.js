(() => {
  const data = document.getElementById('replay-data');
  if (!data) return;

  const {positions, symbols, names} = JSON.parse(data.textContent);
  const cells = document.getElementById('replay-board').querySelectorAll('[data-coordinate]');
  const controls = document.getElementById('replay-controls');
  const buttons = controls.querySelectorAll('[data-replay-step]');
  const status = document.getElementById('replay-position');
  const last = positions.length - 1;
  let index = 0;

  function render() {
    const {fen, move} = positions[index];
    const pieces = fen.split(' ', 1)[0].replaceAll('/', '').replace(/[1-8]/g, count => '.'.repeat(Number(count)));
    cells.forEach((cell, coordinateIndex) => {
      const code = pieces[coordinateIndex];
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
  }

  buttons.forEach(button => button.addEventListener('click', () => {
    const target = {first: 0, previous: index - 1, next: index + 1, last};
    index = Math.max(0, Math.min(last, target[button.dataset.replayStep]));
    render();
  }));
  render();
  controls.hidden = false;
})();
