(() => {
  const root = document.querySelector('[data-room-list]');
  if (!root) return;
  const items = root.querySelector('[data-items]');
  const status = root.querySelector('[data-status]');
  const pages = root.querySelector('[data-pages]');
  const search = root.querySelector('[data-search]');
  const total = root.querySelector('[data-total]');
  let sequence = 0, currentPage = 1, totalPages = 1;
  function urlState() {
    const params = new URLSearchParams(location.search);
    const page = Number(params.get('page') || 1);
    return {q: params.get('q') || '', page: Number.isSafeInteger(page) && page > 0 ? page : 1};
  }
  function setUrl(q, page, replace = false) {
    const url = new URL(location.href);
    if (q) url.searchParams.set('q', q); else url.searchParams.delete('q');
    if (page > 1) url.searchParams.set('page', page); else url.searchParams.delete('page');
    history[replace ? 'replaceState' : 'pushState']({}, '', url);
  }
  function text(tag, value, classes) {
    const el = document.createElement(tag); el.textContent = value; el.className = classes; return el;
  }
  async function load() {
    const id = ++sequence, state = urlState();
    if (search) search.elements.q.value = state.q;
    items.replaceChildren(); items.setAttribute('aria-busy', 'true'); pages.hidden = true;
    status.textContent = '正在載入房間…'; if (total) total.textContent = '';
    const url = new URL(root.dataset.url, location.href);
    url.searchParams.set('page', state.page); if (search && state.q) url.searchParams.set('q', state.q);
    try {
      const response = await fetch(url, {headers: {'Accept': 'application/json'}});
      if (id !== sequence) return;
      if (response.status === 401) {
        status.replaceChildren(document.createTextNode('登入已逾時，請 '));
        const link = document.createElement('a'); link.href = root.dataset.login + '?next=' + encodeURIComponent(location.pathname + location.search); link.textContent = '重新登入'; link.className = 'underline'; status.append(link); return;
      }
      if (!response.ok) throw new Error('request failed');
      const data = await response.json(); if (id !== sequence) return;
      currentPage = data.page; totalPages = data.total_pages;
      if (data.page !== state.page) setUrl(state.q, data.page, true);
      if (total) total.textContent = `共 ${data.total} 間房間`;
      status.textContent = data.items.length ? '' : (state.q ? '沒有符合搜尋條件的房間。' : '目前沒有房間。');
      for (const room of data.items) {
        const link = document.createElement('a'); link.href = room.detail_url; link.className = 'paper-card block rounded-2xl p-6 theme-hover-border';
        link.append(text('h2', room.name, 'text-xl font-bold'), text('p', room.code, 'mt-2 theme-muted'));
        if (!root.dataset.group) link.append(text('p', `建立者：${room.owner_name}`, 'mt-2 theme-muted'), text('p', `所屬群組：${room.group_name || '無'}`, 'mt-2 theme-muted'));
        items.append(link);
      }
      pages.hidden = data.total_pages <= 1;
      root.querySelector('[data-page-label]').textContent = `第 ${data.page} / ${data.total_pages} 頁`;
      root.querySelector('[data-prev]').disabled = data.page <= 1; root.querySelector('[data-next]').disabled = data.page >= data.total_pages;
    } catch (error) {
      if (id !== sequence) return;
      status.replaceChildren(document.createTextNode('無法載入房間，請稍後再試。 '));
      const retry = text('button', '重試', 'underline font-bold'); retry.type = 'button'; retry.addEventListener('click', load); status.append(retry);
    } finally { if (id === sequence) items.setAttribute('aria-busy', 'false'); }
  }
  if (search) search.addEventListener('submit', event => { event.preventDefault(); setUrl(search.elements.q.value.trim(), 1); load(); });
  root.querySelector('[data-prev]').addEventListener('click', () => { if (currentPage > 1) { setUrl(urlState().q, currentPage - 1); load(); } });
  root.querySelector('[data-next]').addEventListener('click', () => { if (currentPage < totalPages) { setUrl(urlState().q, currentPage + 1); load(); } });
  addEventListener('popstate', load); root.addEventListener('rooms:refresh', load); load();
})();
