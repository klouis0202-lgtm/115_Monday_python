(() => {
  const board = document.getElementById('chess-board');
  if (!board) return;
  const flip = document.getElementById('flip-board');
  const selection = document.getElementById('selection');
  flip.hidden = false;
  board.addEventListener('click', event => {
    const cell = event.target.closest('.square');
    if (!cell || !board.contains(cell)) return;
    const wasSelected = cell.getAttribute('aria-pressed') === 'true';
    board.querySelectorAll('.square').forEach(square => square.setAttribute('aria-pressed', 'false'));
    cell.setAttribute('aria-pressed', String(!wasSelected));
    selection.textContent = wasSelected ? '點選格子可查看棋子與座標。' : cell.getAttribute('aria-label');
  });
  board.addEventListener('keydown', event => {
    const directions = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -8, ArrowDown: 8 };
    if (!(event.key in directions)) return;
    const cells = Array.from(board.children);
    const index = cells.indexOf(document.activeElement);
    if (index < 0) return;
    event.preventDefault();
    const target = index + directions[event.key];
    if (target < 0 || target >= 64) return;
    if ((event.key === 'ArrowLeft' || event.key === 'ArrowRight') && Math.floor(index / 8) !== Math.floor(target / 8)) return;
    cells[target].focus();
  });
  flip.addEventListener('click', () => {
    const orientation = board.dataset.orientation === 'black' ? 'white' : 'black';
    board.dataset.orientation = orientation;
    Array.from(board.children).reverse().forEach(cell => board.appendChild(cell));
    const bottomBlack = orientation === 'black';
    document.getElementById('bottom-player').textContent = bottomBlack ? '黑方' : '白方';
    document.getElementById('top-player').textContent = bottomBlack ? '白方' : '黑方';
    document.getElementById('bottom-token').classList.toggle('black', bottomBlack);
    document.getElementById('top-token').classList.toggle('black', !bottomBlack);
    const ownBottom = orientation === board.dataset.playerColor;
    document.getElementById('bottom-role').textContent = ownBottom ? '我方' : '對手';
    document.getElementById('top-role').textContent = ownBottom ? '對手' : '我方';
    selection.textContent = '已翻轉棋盤，' + (bottomBlack ? '黑方' : '白方') + '在下方。';
  });
})();