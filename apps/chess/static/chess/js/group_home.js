(async () => {
  const preview = document.querySelector('[data-shared-preview]');
  if (!preview) return;

  const fullList = preview.querySelector('[data-shared-list-link]');
  const items = preview.querySelector('[data-shared-items]');
  const status = preview.querySelector('[data-shared-status]');

  function showStatus(kind) {
    status.textContent = status.dataset[kind];
    status.hidden = false;
  }

  function previewItem(entry, listUrl) {
    const sourceLink = entry.querySelector('a[data-share-link]');
    const path = sourceLink?.getAttribute('href');
    if (!path) throw new Error('Missing shared replay link');

    const url = new URL(path, listUrl);
    const replayId = url.pathname.slice(listUrl.pathname.length);
    if (url.origin !== listUrl.origin || !url.pathname.startsWith(listUrl.pathname) ||
        !/^[1-9][0-9]*\/$/.test(replayId) || url.search || url.hash) {
      throw new Error('Invalid shared replay link');
    }

    const item = document.createElement('li');
    const link = document.createElement('a');
    link.href = url.href;
    const title = document.createElement('span');
    title.textContent = sourceLink.textContent.trim();
    const meta = document.createElement('span');
    meta.textContent = ['result', 'author', 'date']
      .map(field => entry.querySelector(`[data-share-${field}]`).textContent.trim())
      .filter(Boolean)
      .join(' · ');
    link.append(title, meta);
    item.append(link);
    return item;
  }

  try {
    const listUrl = new URL(fullList.href);
    if (listUrl.origin !== location.origin) throw new Error('Invalid shared list origin');
    const response = await fetch(listUrl, {
      mode: 'same-origin', redirect: 'error', cache: 'no-store',
    });
    if (!response.ok || response.redirected || response.url !== listUrl.href) {
      throw new Error('Shared list unavailable');
    }

    const source = new DOMParser().parseFromString(await response.text(), 'text/html');
    const list = source.querySelector('[data-shared-list]');
    if (!list || list.dataset.sharedList !== preview.dataset.sharedPreview) {
      throw new Error('Invalid shared list');
    }
    const entries = Array.from(list.querySelectorAll('[data-share-entry]')).slice(0, 3);
    if (!entries.length) {
      showStatus('empty');
      return;
    }

    items.append(...entries.map(entry => previewItem(entry, listUrl)));
    items.hidden = false;
    status.hidden = true;
  } catch {
    showStatus('unavailable');
  }
})();
