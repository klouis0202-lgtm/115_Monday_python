(() => {
  const board = document.getElementById('chess-board');
  if (!board) return;
  const flip = document.getElementById('flip-board');
  const selection = document.getElementById('selection');
  const warning = document.getElementById('move-warning');
  const computerTurn = board.dataset.computerTurn === 'true';
  const gameOngoing = board.dataset.gameStatus === 'ongoing';
  const engineEnabled = Boolean(board.dataset.engineStart);
  const cells = new Map(Array.from(board.children, cell => [cell.dataset.coordinate, cell]));
  const movesFrom = new Map();
  const markedCells = new Map();
  for (const move of JSON.parse(document.getElementById('game-legal-moves').textContent)) {
    const origin = move.slice(0, 2);
    if (!movesFrom.has(origin)) movesFrom.set(origin, []);
    movesFrom.get(origin).push(move);
  }
  flip.hidden = false;
  let selected = null;
  let busy = false;
  const csrf = document.querySelector('[name=csrfmiddlewaretoken]').value;

  function clearSelection() {
    selected?.setAttribute('aria-pressed', 'false');
    selected = null;
    for (const [cell, label] of markedCells) {
      delete cell.dataset.legalTarget;
      cell.setAttribute('aria-label', label);
    }
    markedCells.clear();
  }

  function selectPiece(cell, moves) {
    clearSelection();
    selected = cell;
    cell.setAttribute('aria-pressed', 'true');
    selection.textContent = cell.getAttribute('aria-label');
    for (const move of moves) {
      const target = cells.get(move.slice(2, 4));
      if (!target || markedCells.has(target)) continue;
      const label = target.getAttribute('aria-label');
      // Among legal moves, a pawn moving diagonally to an empty square is en passant.
      const enPassant = cell.dataset.piece.toLowerCase() === 'p' && move[0] !== move[2] && !target.dataset.piece;
      const capture = Boolean(target.dataset.piece) || enPassant;
      markedCells.set(target, label);
      target.dataset.legalTarget = capture ? 'capture' : 'move';
      target.setAttribute('aria-label', label + (capture ? '，可吃子' : '，可移動'));
    }
  }

  function refreshGame(result) {
    clearAnalysis();
    if (result.move_notice || result.status === 'finished') {
      const state = {...history.state};
      if (result.move_notice) state.pendingMoveNotice = {...result.move_notice, fen: result.fen};
      if (result.status === 'finished') state.openGameReview = true;
      history.replaceState(state, '');
    }
    location.reload();
  }

  function showMoveNotice() {
    const {pendingMoveNotice, ...state} = history.state ?? {};
    if (!pendingMoveNotice) return;
    history.replaceState(state, '');
    const {fen, color, kind} = pendingMoveNotice;
    if (fen !== board.dataset.fen || !['white', 'black'].includes(color)) return;
    if (kind !== 'check' && kind !== 'checkmate') return;

    const notice = document.getElementById('move-notice');
    const side = color === 'white' ? '白方' : '黑方';
    notice.dataset.kind = kind;
    notice.textContent = kind === 'checkmate' ? `將死，${side}獲勝` : `${side}被將軍`;
    setTimeout(() => {
      notice.textContent = '';
      delete notice.dataset.kind;
      notice.dispatchEvent(new Event('move-notice-closed'));
    }, 2000);
  }

  async function send(url, payload) {
    busy = true;
    clearSelection();
    warning.textContent = '';
    const messages = {
      invalid_move: '這步不符合西洋棋規則，請重新選擇走法。',
      stale_position: '局面已變更，請重新載入棋盤。',
      wrong_turn: '輪到電腦走棋，請稍候。',
      game_finished: '對局已結束，請重新載入棋盤。',
      draw_unavailable: '目前的局面不符合宣告和棋的條件。',
    };
    try {
      const response = await fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf}, body: JSON.stringify(payload)});
      const result = await response.json().catch(() => null);
      if (response.ok && result) {
        refreshGame(result);
        return;
      }
      if (['stale_position', 'wrong_turn', 'game_finished'].includes(result?.error)) movesFrom.clear();
      warning.textContent = messages[result?.error] || '暫時無法完成操作，請重試。';
    } catch {
      warning.textContent = '暫時無法完成操作，請重試。';
    }
    busy = false;
  }
  board.addEventListener('click', async event => {
    const cell = event.target.closest('.square');
    if (!cell || !board.contains(cell) || busy) return;
    if (computerTurn || !gameOngoing) {
      selection.textContent = cell.getAttribute('aria-label');
      if (computerTurn && gameOngoing) warning.textContent = '輪到電腦走棋，請稍候。';
      return;
    }
    if (cell === selected) {
      clearSelection();
      warning.textContent = '';
      return;
    }
    const to = cell.dataset.coordinate;
    if (movesFrom.has(to)) {
      selectPiece(cell, movesFrom.get(to));
      warning.textContent = '';
      return;
    }
    if (!selected) {
      selection.textContent = cell.getAttribute('aria-label');
      return;
    }
    const from = selected.dataset.coordinate;
    const destination = from + to;
    const choices = movesFrom.get(from).filter(move => move.startsWith(destination));
    if (!choices.length) {
      warning.textContent = '這步不符合西洋棋規則，請重新選擇走法。';
      return;
    }
    let move = choices[0];
    if (move.length === 5) {
      const choice = prompt('升變為 q（后）、r（車）、b（象）或 n（馬）', 'q');
      if (choice === null) return;
      move = destination + choice.trim().toLowerCase();
      if (!choices.includes(move)) {
        warning.textContent = '請選擇后、車、象或馬來升變。';
        return;
      }
    }
    await send(board.dataset.moveUrl, {move, fen: board.dataset.fen});
  });
  document.getElementById('claim-draw').addEventListener('click', async event => {
    if (busy) return;
    await send(event.currentTarget.dataset.url, {});
  });
  const engineStatus = document.getElementById('engine-status');
  const retry = document.getElementById('engine-retry');
  let token = null;
  let timer = null;
  let analysisRequest = 0;
  let pageHidden = false;
  let startingEngine = false;
  let playingComputerMove = false;
  let reloadForComputer = false;
  let reloadForAnalysis = false;
  const analysisToggle = document.getElementById('analysis-toggle');
  const analysisPanel = document.getElementById('analysis-panel');
  const analysisStatus = document.getElementById('analysis-status');
  const analysisRetry = document.getElementById('analysis-retry');
  const analysisResult = document.getElementById('analysis-result');
  const analysisMove = document.getElementById('analysis-move');
  const analysisMoveDescription = document.getElementById('analysis-move-description');
  const analysisScore = document.getElementById('analysis-score');
  const analysisCandidates = document.getElementById('analysis-candidates');
  const adviceKey = `chessoracle:advice:${board.dataset.engineAnalysis}`;
  let adviceVisible = !analysisToggle;
  if (analysisToggle) {
    try {
      adviceVisible = sessionStorage.getItem(adviceKey) === 'shown';
    } catch (_) {
      // The button still works on this page when storage is unavailable.
    }
  }
  const pawnScore = new Intl.NumberFormat('en-US', {
    minimumFractionDigits: 2, maximumFractionDigits: 2, signDisplay: 'exceptZero', useGrouping: false,
  });

  function clearAnalysis() {
    if (!engineEnabled) return;
    analysisRequest++;
    analysisRetry.hidden = true;
    analysisResult.hidden = true;
    if (analysisCandidates) {
      analysisCandidates.replaceChildren();
    } else {
      analysisMove.textContent = '';
      analysisMoveDescription.hidden = true;
      analysisMoveDescription.textContent = '';
      analysisScore.textContent = '';
    }
  }

  function renderAdviceToggle() {
    analysisToggle.textContent = adviceVisible ? '隱藏 Stockfish 建議' : '顯示 Stockfish 建議';
    analysisToggle.setAttribute('aria-expanded', String(adviceVisible));
    analysisPanel.hidden = !adviceVisible;
    if (!adviceVisible) return;
    if (computerTurn) analysisStatus.textContent = '電腦落子後將更新建議。';
    else if (!token) analysisStatus.textContent = '等待引擎就緒。';
  }

  function formatScore(result) {
    return Number.isInteger(result.mate)
      ? (result.mate > 0 ? '白方' : '黑方') + ' ' + Math.abs(result.mate) + ' 步將殺'
      : pawnScore.format(result.centipawn / 100);
  }

  function renderCandidates(result) {
    const rows = result.candidates.map((candidate, index) => {
      const row = document.createElement('tr');
      const move = document.createElement('td');
      move.textContent = candidate.san;
      if (index === 0) {
        const best = document.createElement('strong');
        best.textContent = 'Stockfish 最佳';
        const description = document.createElement('p');
        description.textContent = result.move_description;
        move.append(best, description);
      }
      const score = document.createElement('td');
      score.textContent = formatScore(candidate);
      row.append(move, score);
      return row;
    });
    analysisCandidates.replaceChildren(...rows);
  }

  function showAnalysisFailure(code) {
    const messages = {
      analysis_timeout: '局面分析逾時。',
      engine_exited: 'Stockfish 已停止，無法完成分析。',
      invalid_lease: '引擎連線已失效。',
      engine_not_ready: '引擎尚未就緒。',
      analysis_busy: '引擎正在處理另一筆分析。',
      stale_position: '局面已變更，請重新載入。',
      wrong_turn: '棋局已更新，請重新載入。',
      game_finished: '對局已結束，請重新載入。',
    };
    if (['analysis_timeout', 'engine_exited', 'invalid_lease', 'engine_not_ready', 'analysis_failed'].includes(code)) {
      resetEngineConnection();
      engineStatus.textContent = 'Stockfish 連線中斷';
    }
    reloadForAnalysis = ['stale_position', 'wrong_turn', 'game_finished'].includes(code);
    analysisStatus.textContent = messages[code] || '局面分析失敗。';
    analysisRetry.textContent = reloadForAnalysis ? '重新載入局面' : '重試分析';
    analysisRetry.hidden = false;
  }

  async function analysePosition() {
    if (!adviceVisible || pageHidden || !gameOngoing || computerTurn || !token) return;
    clearAnalysis();
    const request = analysisRequest;
    const fen = board.dataset.fen;
    analysisStatus.textContent = '正在分析目前局面…';
    try {
      const response = await fetch(board.dataset.engineAnalysis, {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf},
        body: JSON.stringify({token, fen}),
      });
      const result = await response.json();
      if (request !== analysisRequest || fen !== board.dataset.fen) return;
      if (!response.ok) {
        showAnalysisFailure(result.error);
        return;
      }
      if (result.fen !== fen) {
        showAnalysisFailure('stale_position');
        return;
      }
      if (analysisCandidates) {
        if (!result.candidates?.length) {
          showAnalysisFailure('analysis_unavailable');
          return;
        }
        renderCandidates(result);
      } else {
        analysisMove.textContent = result.san;
        if (typeof result.move_description === 'string' && result.move_description.trim()) {
          analysisMoveDescription.textContent = result.move_description;
          analysisMoveDescription.hidden = false;
        }
        analysisScore.textContent = formatScore(result);
      }
      analysisResult.hidden = false;
      analysisStatus.textContent = '';
    } catch (_) {
      if (request === analysisRequest && fen === board.dataset.fen) showAnalysisFailure();
    }
  }

  function resetEngineConnection() {
    clearInterval(timer);
    stopEngine(token);
    token = null;
  }

  function showComputerFailure(code) {
    const messages = {
      analysis_timeout: 'Stockfish 思考逾時。',
      analysis_busy: 'Stockfish 正在處理另一筆走棋請求。',
      strength_unavailable: 'Stockfish 無法套用這局的棋力。',
      move_unavailable: 'Stockfish 沒有回傳可用的走法。',
    };
    if (['analysis_timeout', 'engine_exited', 'invalid_lease', 'analysis_failed'].includes(code)) {
      resetEngineConnection();
    }
    reloadForComputer = ['stale_position', 'wrong_turn', 'game_finished'].includes(code);
    engineStatus.textContent = reloadForComputer
      ? '棋局已更新，請重新載入。'
      : messages[code] || '電腦走棋失敗。';
    retry.textContent = reloadForComputer ? '重新載入局面' : '重試電腦走棋';
    retry.hidden = false;
  }

  async function playComputerMove() {
    if (pageHidden || !computerTurn || !token || playingComputerMove) return;
    const lease = token;
    playingComputerMove = true;
    retry.hidden = true;
    engineStatus.textContent = 'Stockfish 思考中…';
    try {
      const response = await fetch(board.dataset.computerMove, {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf},
        body: JSON.stringify({token: lease, fen: board.dataset.fen}),
      });
      const result = await response.json();
      if (pageHidden || token !== lease) return;
      if (response.ok) refreshGame(result);
      else showComputerFailure(result.error);
    } catch (_) {
      if (!pageHidden && token === lease) showComputerFailure();
    } finally {
      playingComputerMove = false;
    }
  }

  async function startEngine() {
    if (!engineEnabled || pageHidden || startingEngine || token || !gameOngoing) return;
    startingEngine = true;
    clearAnalysis();
    retry.hidden = true;
    engineStatus.textContent = 'Stockfish 啟動中…';
    if (adviceVisible && !computerTurn) analysisStatus.textContent = '等待引擎就緒。';
    try {
      const response = await fetch(board.dataset.engineStart, {method: 'POST', headers: {'X-CSRFToken': csrf}});
      if (!response.ok) throw new Error();
      const lease = (await response.json()).token;
      if (pageHidden) {
        stopEngine(lease);
        return;
      }
      token = lease;
      engineStatus.textContent = 'Stockfish 已就緒';
      timer = setInterval(async () => {
        try {
          const result = await fetch(board.dataset.engineLease, {
            method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf},
            body: JSON.stringify({token: lease, action: 'renew'}),
          });
          if (!result.ok) throw new Error();
        } catch (_) {
          if (token !== lease) return;
          clearAnalysis();
          resetEngineConnection();
          engineStatus.textContent = 'Stockfish 連線中斷';
          if (adviceVisible && !computerTurn) analysisStatus.textContent = '引擎連線已失效，暫時無法分析。';
          retry.hidden = false;
        }
      }, 15000);
      if (computerTurn) playComputerMove();
      else analysePosition();
    } catch (_) {
      if (pageHidden) return;
      engineStatus.textContent = 'Stockfish 啟動失敗';
      if (adviceVisible && !computerTurn) analysisStatus.textContent = '引擎尚未就緒，暫時無法分析。';
      retry.hidden = false;
    } finally {
      startingEngine = false;
    }
  }
  function stopEngine(lease) {
    if (!lease) return;
    fetch(board.dataset.engineLease, {
      method: 'POST', keepalive: true,
      headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf},
      body: JSON.stringify({token: lease, action: 'stop'}),
    }).catch(() => {});
  }

  retry?.addEventListener('click', () => {
    if (reloadForComputer) location.reload();
    else if (computerTurn && token) playComputerMove();
    else startEngine();
  });
  analysisRetry?.addEventListener('click', () => {
    if (!adviceVisible) return;
    if (reloadForAnalysis) location.reload();
    else if (token) analysePosition();
    else startEngine();
  });
  if (analysisToggle) {
    analysisToggle.addEventListener('click', () => {
      adviceVisible = !adviceVisible;
      try {
        sessionStorage.setItem(adviceKey, adviceVisible ? 'shown' : 'hidden');
      } catch (_) {
        // Keep the new preference in memory for this page.
      }
      if (!adviceVisible) {
        clearAnalysis();
        analysisStatus.textContent = '';
      }
      renderAdviceToggle();
      analysePosition();
    });
    renderAdviceToggle();
    analysisToggle.hidden = false;
  }
  if (engineEnabled) {
    window.addEventListener('pagehide', () => {
      pageHidden = true;
      clearAnalysis();
      resetEngineConnection();
    });
  }
  window.addEventListener('pageshow', event => {
    if (event.persisted) location.reload();
  });
  showMoveNotice();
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
    if (board.dataset.gameMode !== 'manual') {
      const ownBottom = orientation === board.dataset.playerColor;
      document.getElementById('bottom-role').textContent = ownBottom ? '我方' : '對手';
      document.getElementById('top-role').textContent = ownBottom ? '對手' : '我方';
    }
    selection.textContent = '已翻轉棋盤，' + (bottomBlack ? '黑方' : '白方') + '在下方。';
  });
})();
