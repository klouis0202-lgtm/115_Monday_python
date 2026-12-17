(() => {
  const review = document.getElementById('game-review');
  if (!review) return;

  const openButton = document.getElementById('open-game-review');
  const pageStatus = document.getElementById('review-page-status');
  const status = document.getElementById('review-status');
  const retry = document.getElementById('review-retry');
  const figure = document.getElementById('review-figure');
  const chart = document.getElementById('review-chart');
  const pointText = document.getElementById('review-point');
  const keySection = document.getElementById('review-key-section');
  const empty = document.getElementById('review-empty');
  const moves = document.getElementById('review-key-moves');
  const readOnly = review.dataset.readonly === 'true';
  const replayUrl = review.dataset.replayUrl;
  const sharedBoard = readOnly ? document.getElementById('replay-board') : null;
  const sides = review.dataset.perspective === 'white'
    ? {player: '白方', opponent: '黑方'} : {player: readOnly ? '分享者' : '你方', opponent: '電腦'};
  const csrf = review.querySelector('[name=csrfmiddlewaretoken]')?.value;
  const svgNamespace = 'http://www.w3.org/2000/svg';
  const moveLabels = {
    blunder: '重大失誤', conversion: '把握機會', defense: '關鍵防守',
    computer_chance: '電腦給出機會', computer_advantage: '電腦取得優勢',
    checkmate: '實戰將死', draw: '實戰和棋',
  };
  let latest = null;
  let geometry = null;
  let timer;
  let active = true;
  let requested = false;
  let retryOnOpen = true;
  let jumpingToReplay = false;

  function openReview() {
    review.showModal();
    if (latest && !figure.hidden) drawChart(latest.points, latest.key_moves);
  }

  function openReviewOnFirstView() {
    const {openGameReview, reviewOpened, ...state} = history.state ?? {};
    const key = `chess-review-seen:${review.dataset.url}`;
    let seen = reviewOpened;
    try { seen ||= sessionStorage.getItem(key) === '1'; } catch (_) { /* Keep the history entry as fallback. */ }
    if (!openGameReview && seen) return;

    openReview();
    history.replaceState({...state, reviewOpened: true}, '');
    try { sessionStorage.setItem(key, '1'); } catch (_) { /* History still tracks this page. */ }
  }

  function svgElement(name, attributes, label) {
    const node = document.createElementNS(svgNamespace, name);
    for (const [attribute, value] of Object.entries(attributes)) node.setAttribute(attribute, value);
    if (label) node.textContent = label;
    return node;
  }

  function moveNotation(move) {
    return `${move.round}${move.side === 'white' ? '.' : '…'} ${move.san}`;
  }

  function describePoint(point) {
    if (!point) return '此局面缺少評估';
    if (point.kind === 'terminal' && point.side === 'draw') return '實戰結果：和棋';
    const side = sides[point.side];
    if (point.kind === 'terminal') return `實戰結果：${side}獲勝`;
    if (point.kind === 'mate') return `Stockfish 預測${side}可在 ${point.distance} 步內將殺`;
    return `Stockfish 評估 ${point.cp > 0 ? '+' : ''}${(point.cp / 100).toFixed(2)}`;
  }

  function drawChart(points, keyMoves) {
    const width = Math.max(chart.clientWidth, 240);
    const center = 124;
    const left = 48;
    const right = width - 14;
    const range = points.reduce((largest, point) => point?.kind === 'cp'
      ? Math.max(largest, Math.ceil(Math.abs(point.cp) / 100)) : largest, 2);
    const x = index => left + index * (right - left) / Math.max(points.length - 1, 1);
    const y = point => {
      if (point.kind === 'cp') return center - point.cp / (100 * range) * 82;
      if (point.side === 'draw') return center;
      return center + (point.side === 'player' ? -105 : 105);
    };
    geometry = {left, right, width};
    chart.setAttribute('viewBox', `0 0 ${width} 248`);
    chart.replaceChildren();
    for (const [level, label] of [[42, `+${range}`], [center, '0'], [206, `−${range}`]]) {
      chart.append(
        svgElement('line', {x1: left, x2: right, y1: level, y2: level,
          class: level === center ? 'review-zero' : 'review-grid'}),
        svgElement('text', {x: left - 8, y: level + 4, 'text-anchor': 'end', class: 'review-chart-label'}, label),
      );
    }

    let segments = '';
    points.forEach((point, index) => {
      if (!point) return;
      const coordinates = `${x(index)},${y(point)}`;
      if (points[index - 1]) segments += ` L${coordinates}`;
      else segments += ` M${coordinates}${points[index + 1] ? '' : ' l0,0'}`;
    });
    chart.append(svgElement('path', {class: 'review-curve', d: segments.trim()}));

    for (const move of keyMoves) {
      const point = points[move.index];
      if (!point) continue;
      const label = `${moveNotation(move)} · ${moveLabels[move.kind]} · ${describePoint(point)}`;
      const link = svgElement('a', {
        href: `#review-move-${move.index}`, class: 'review-marker-link', 'aria-label': label,
      });
      link.append(
        svgElement('title', {}, label),
        svgElement('circle', {cx: x(move.index), cy: y(point), r: 5,
          class: move.kind === 'blunder' ? 'review-marker review-marker-blunder' : 'review-marker'}),
      );
      chart.append(link);
    }
  }

  function renderMoves(keyMoves, complete) {
    keySection.hidden = !complete && keyMoves.length === 0;
    empty.hidden = keyMoves.length !== 0;
    moves.replaceChildren(...keyMoves.map(move => {
      const entry = document.createElement('li');
      entry.id = `review-move-${move.index}`;
      const hasPly = Number.isInteger(move.index) && move.index > 0;
      const linksToReplay = hasPly && replayUrl;
      const sharedJump = hasPly && sharedBoard && move.index <= Number(sharedBoard.dataset.replayLastPly);
      const title = document.createElement(linksToReplay ? 'a' : sharedJump ? 'button' : 'strong');
      title.textContent = `${moveNotation(move)} · ${move.side === 'white' ? '白方' : '黑方'} · ${moveLabels[move.kind]}`;
      if (linksToReplay) {
        title.className = 'review-replay-link';
        title.setAttribute('href', `${replayUrl}?ply=${move.index}#replay-board`);
      } else if (sharedJump) {
        title.type = 'button';
        title.className = 'review-replay-link';
        title.addEventListener('click', () => {
          jumpingToReplay = true;
          review.close();
          sharedBoard.dispatchEvent(new CustomEvent('replay-jump', {detail: move.index}));
        });
      }
      const fact = document.createElement('p');
      fact.textContent = move.fact;
      entry.append(title, fact);
      if (move.engine_comment) {
        const note = document.createElement('p');
        note.className = 'review-engine-note';
        note.textContent = `Stockfish 判讀：${move.engine_comment}`;
        entry.append(note);
      }
      return entry;
    }));
  }

  function render(data) {
    latest = data;
    const evaluated = data.points.filter(Boolean).length;
    const message = {
      idle: readOnly ? '這局還沒有賽後分析。' : '等待分析…',
      queued: '賽後分析已加入佇列。',
      running: `正在分析 · ${evaluated} / ${data.points.length} 個局面`,
      retry: readOnly ? '賽後分析尚未完成。' : '分析未完成。可以重試，已完成的評估會保留。',
      invalid: '儲存的棋譜無法驗證，無法產生賽後回顧。',
      disabled: '這局目前無法提供賽後分析。',
      unavailable: '暫時無法載入賽後分析。',
      complete: '',
    };
    pageStatus.textContent = status.textContent = message[data.state];
    status.hidden = data.state === 'complete';
    if (retry) retry.hidden = data.state !== 'retry';
    figure.hidden = evaluated === 0 || data.state === 'invalid';
    if (review.open && !figure.hidden) drawChart(data.points, data.key_moves);
    if (keySection) renderMoves(data.key_moves, data.state === 'complete');
  }

  async function loadReview(method = 'GET') {
    if (!active || requested || (readOnly && method !== 'GET')) return;
    clearTimeout(timer);
    requested = true;
    if (retry) retry.disabled = true;
    let nextMethod;
    try {
      const headers = {'Accept': 'application/json'};
      if (csrf) headers['X-CSRFToken'] = csrf;
      const response = await fetch(review.dataset.url, {method, headers});
      if (!response.ok || response.redirected) throw new Error('Review request failed');
      const data = await response.json();
      if (!active) return;
      render(data);
      if (!readOnly && method === 'GET' && (data.state === 'idle' || (retryOnOpen && data.state === 'retry'))) {
        nextMethod = 'POST';
      }
      retryOnOpen = false;
      if (data.state === 'queued' || data.state === 'running') timer = setTimeout(loadReview, 2000);
    } catch (_) {
      if (!active) return;
      if (readOnly) {
        render({state: 'unavailable', points: [], key_moves: []});
        pointText.hidden = true;
      } else {
        status.hidden = false;
        pageStatus.textContent = status.textContent = '暫時無法載入賽後分析。';
        retry.hidden = false;
      }
    } finally {
      requested = false;
      if (retry) retry.disabled = false;
    }
    if (nextMethod) loadReview(nextMethod);
  }

  openButton.addEventListener('click', () => {
    openReview();
    if (readOnly) loadReview();
  });
  review.addEventListener('close', () => {
    if (!jumpingToReplay) openButton.focus();
    jumpingToReplay = false;
  });
  retry?.addEventListener('click', () => loadReview('POST'));
  chart.addEventListener('pointermove', event => {
    if (!latest || !geometry) return;
    const rect = chart.getBoundingClientRect();
    const {left, right, width} = geometry;
    const relative = ((event.clientX - rect.left) * width / rect.width - left) / (right - left);
    const index = Math.round(Math.min(1, Math.max(0, relative)) * (latest.points.length - 1));
    pointText.textContent = `${index === 0 ? '起始局面' : `第 ${index} 次落子後`} · ${describePoint(latest.points[index])}`;
    pointText.hidden = false;
  });
  chart.addEventListener('pointerleave', () => { pointText.hidden = true; });
  new ResizeObserver(() => {
    if (review.open && latest && !figure.hidden && chart.clientWidth !== geometry?.width) drawChart(latest.points, latest.key_moves);
  }).observe(review);
  window.addEventListener('pagehide', () => { active = false; clearTimeout(timer); });
  window.addEventListener('pageshow', event => {
    if (event.persisted) {
      active = true;
      retryOnOpen = true;
      loadReview();
    }
  });
  openButton.hidden = false;
  pageStatus.textContent = status.textContent;
  if (!readOnly) {
    const notice = document.getElementById('move-notice');
    if (notice?.dataset.kind === 'checkmate') {
      notice.addEventListener('move-notice-closed', openReviewOnFirstView, {once: true});
    } else {
      openReviewOnFirstView();
    }
  }
  loadReview();
})();
