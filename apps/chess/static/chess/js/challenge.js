(() => {
  const form = document.getElementById('challenge-submit');
  if (!form) return;

  const board = document.getElementById('challenge-board');
  const moveField = document.getElementById('challenge-uci');
  const status = document.getElementById('challenge-status');
  const confirm = document.getElementById('challenge-confirm');
  const promotion = document.getElementById('challenge-promotion');
  const promotionPiece = document.getElementById('challenge-promotion-piece');
  const moves = JSON.parse(document.getElementById('challenge-legal-moves').textContent);
  const cells = Array.from(board.querySelectorAll('button[data-coordinate]'));
  const origins = new Set(moves.map(move => move.slice(0, 2)));
  let pending = false;
  let locked = false;
  let origin = '';
  let destination = '';
  let choices = [];
  let cursor = 0;

  function message(text, state) {
    status.textContent = text;
    status.dataset.state = state;
  }

  function update() {
    const prefix = origin + destination;
    const move = prefix + (promotion.hidden ? '' : promotionPiece.value);
    moveField.value = choices.includes(move) ? move : '';
    confirm.disabled = pending || locked || !moveField.value;
    for (const cell of cells) {
      const square = cell.dataset.coordinate;
      const target = origin && moves.some(candidate => candidate.startsWith(origin + square));
      cell.setAttribute('aria-pressed', String(square === origin || square === destination));
      cell.classList.toggle('challenge-target', Boolean(target));
    }
  }

  function select(square) {
    if (pending || locked) return;
    if (origin && moves.some(move => move.startsWith(origin + square))) {
      destination = square;
      choices = moves.filter(move => move.startsWith(origin + destination));
      const promotes = choices[0].length === 5;
      promotion.hidden = !promotes;
      if (promotes) {
        promotionPiece.value = '';
        const available = choices.map(move => move[4]);
        for (const option of promotionPiece.options) {
          option.disabled = Boolean(option.value) && !available.includes(option.value);
        }
        promotionPiece.focus();
        message(`${origin} → ${destination}，請選擇升變棋子。`, 'promotion');
      } else {
        message(`${origin} → ${destination}，請確認這一步。`, 'selected');
      }
    } else {
      destination = '';
      choices = [];
      promotion.hidden = true;
      if (origins.has(square)) {
        origin = square;
        message(`已選 ${origin}，請選目的格。`, 'origin');
      } else {
        message('這一步不合法，請改選可走的格子。', 'illegal');
      }
    }
    update();
  }

  function setCursor(index, focus) {
    cells[cursor].tabIndex = -1;
    cursor = index;
    cells[cursor].tabIndex = 0;
    if (focus) cells[cursor].focus();
  }

  for (const [index, cell] of cells.entries()) {
    cell.addEventListener('click', () => {
      setCursor(index, false);
      select(cell.dataset.coordinate);
    });
    cell.addEventListener('keydown', event => {
      const {key} = event;
      if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(key)) return;
      event.preventDefault();
      if (key === 'ArrowLeft' && index % 8 > 0) setCursor(index - 1, true);
      if (key === 'ArrowRight' && index % 8 < 7) setCursor(index + 1, true);
      if (key === 'ArrowUp' && index >= 8) setCursor(index - 8, true);
      if (key === 'ArrowDown' && index < 56) setCursor(index + 8, true);
    });
  }
  promotionPiece.addEventListener('change', () => {
    if (!pending && !locked && promotionPiece.value) {
      message(`${origin} → ${destination}，請確認這一步。`, 'selected');
    }
    update();
  });

  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (pending || locked || !moveField.value) return;
    pending = true;
    promotionPiece.disabled = true;
    update();
    message('正在提交這一步…', 'saving');
    try {
      const response = await fetch(form.action, {
        method: 'POST', body: new FormData(form), credentials: 'same-origin', headers: {'Accept': 'application/json'},
      });
      const result = await response.json();
      if (response.ok && result.accepted) {
        locked = true;
        window.location.assign(form.dataset.next);
      } else if (result.error === 'already_answered' || result.error === 'closed') {
        locked = true;
        window.location.reload();
      } else if (result.error === 'illegal_move') {
        message('伺服器未接受這一步。請改選走法或重試。', 'illegal');
      } else {
        message('這一步尚未提交成功，請重試。', 'retry');
      }
    } catch {
      message('目前無法送出這一步，請重試。', 'retry');
    } finally {
      pending = false;
      promotionPiece.disabled = locked;
      update();
    }
  });
})();
