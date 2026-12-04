(() => {
  const board = document.getElementById('chess-board');
  if (!board) return;
  const flip = document.getElementById('flip-board');
  const selection = document.getElementById('selection');
  flip.hidden = false;
  let selected = null;
  let busy = false;
  const csrf = document.querySelector('[name=csrfmiddlewaretoken]').value;
  async function send(url, payload) {
    const response = await fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf}, body: JSON.stringify(payload)});
    if (!response.ok) throw new Error('無法完成操作，請確認走法或重新整理棋盤。');
    location.reload();
  }
  board.addEventListener('click', async event => {
    const cell = event.target.closest('.square');
    if (!cell || !board.contains(cell) || busy) return;
    if (!selected) {
      selected = cell;
      cell.setAttribute('aria-pressed', 'true');
      selection.textContent = cell.getAttribute('aria-label');
      return;
    }
    const from = selected.dataset.coordinate;
    selected.setAttribute('aria-pressed', 'false');
    const piece = selected.querySelector('.piece').textContent;
    selected = null;
    const to = cell.dataset.coordinate;
    if (from === to) return;
    let promotion = '';
    if ((piece === '♟' || piece === '♙') && (to.endsWith('8') || to.endsWith('1'))) {
      promotion = (prompt('升變為 q（后）、r（車）、b（象）或 n（馬）', 'q') || '').toLowerCase();
      if (!['q', 'r', 'b', 'n'].includes(promotion)) return;
    }
    busy = true;
    try { await send(board.dataset.moveUrl, {move: from + to + promotion, fen: board.dataset.fen}); }
    catch (error) { selection.textContent = error.message; busy = false; }
  });
  document.getElementById('claim-draw').addEventListener('click', async event => {
    try { await send(event.currentTarget.dataset.url, {}); }
    catch (error) { selection.textContent = error.message; }
  });
  const engineStatus = document.getElementById('engine-status');
  const retry = document.getElementById('engine-retry');
  let token = null;
  let timer = null;
  async function startEngine() {
    retry.hidden = true;
    engineStatus.textContent = 'Stockfish 啟動中…';
    try {
      const response = await fetch(board.dataset.engineStart, {method: 'POST', headers: {'X-CSRFToken': csrf}});
      if (!response.ok) throw new Error();
      token = (await response.json()).token;
      engineStatus.textContent = 'Stockfish 已就緒';
      timer = setInterval(async () => {
        try {
          const result = await fetch(board.dataset.engineLease, {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf}, body: JSON.stringify({token, action: 'renew'})});
          if (!result.ok) throw new Error();
        } catch (_) {
          clearInterval(timer); token = null; engineStatus.textContent = 'Stockfish 連線中斷'; retry.hidden = false;
        }
      }, 15000);
    } catch (_) { engineStatus.textContent = 'Stockfish 啟動失敗'; retry.hidden = false; }
  }
  retry.addEventListener('click', startEngine);
  window.addEventListener('pagehide', () => {
    clearInterval(timer);
    if (token) fetch(board.dataset.engineLease, {method: 'POST', keepalive: true, headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf}, body: JSON.stringify({token, action: 'stop'})});
  });
  startEngine();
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