(() => {
  const board = document.querySelector('[data-group-comments]');
  if (!board) return;

  const field = name => board.querySelector(`[data-comments-${name}]`);
  const form = field('form');
  const text = field('text');
  const send = field('send');
  const older = field('older');
  const refresh = field('refresh');
  const expand = field('expand');
  const dialog = document.querySelector('[data-comments-dialog]');
  const list = field('list');
  const loadStatus = field('load-status');
  const sendStatus = field('send-status');
  const endpoint = new URL(board.dataset.url, location.href);
  const timeFormat = new Intl.DateTimeFormat('zh-TW', {
    dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Taipei',
  });
  let firstId;
  let requestId;
  let unavailable = false;
  let loading = false;
  let sending = false;

  function render(comment) {
    const entry = document.createElement('li');
    const meta = document.createElement('div');
    meta.className = 'comment-meta';
    const avatar = document.createElement('span');
    avatar.className = 'comment-avatar';
    avatar.setAttribute('aria-hidden', 'true');
    avatar.textContent = '♟';
    if (comment.avatar_url === endpoint.pathname + comment.id + '/avatar/') {
      const photo = document.createElement('img');
      photo.alt = '';
      photo.loading = 'lazy';
      photo.addEventListener('error', () => photo.remove(), {once: true});
      photo.src = comment.avatar_url;
      avatar.append(photo);
    }
    const author = document.createElement('strong');
    author.textContent = comment.author;
    const time = document.createElement('time');
    time.dateTime = comment.created_at;
    time.textContent = timeFormat.format(new Date(comment.created_at));
    meta.append(avatar, author, time);
    const body = document.createElement('p');
    body.textContent = comment.text;
    entry.append(meta, body);
    return entry;
  }

  function denied(response) {
    if (![401, 403, 404].includes(response.status) && !response.redirected) return false;
    unavailable = true;
    list.replaceChildren();
    older.hidden = true;
    text.disabled = send.disabled = refresh.disabled = true;
    loadStatus.textContent = '這份共享棋譜的留言目前無法存取。';
    sendStatus.textContent = '';
    return true;
  }

  async function load(earlier = false) {
    if (loading || unavailable || (earlier && !firstId)) return;
    loading = true;
    older.disabled = refresh.disabled = true;
    send.disabled = true;
    const url = new URL(endpoint);
    if (earlier) url.searchParams.set('before', firstId);
    try {
      const response = await fetch(url, {headers: {Accept: 'application/json'}});
      if (denied(response)) return;
      if (!response.ok) throw new Error('Unable to read comments');
      const {items, more} = await response.json();
      const entries = items.map(render);
      if (earlier) list.prepend(...entries);
      else list.replaceChildren(...entries);
      firstId = items[0]?.id ?? (earlier ? firstId : undefined);
      older.hidden = !more;
      loadStatus.textContent = firstId ? '' : '目前還沒有留言。';
    } catch {
      loadStatus.textContent = '暫時無法讀取留言，請重新載入。';
    } finally {
      loading = false;
      older.disabled = refresh.disabled = unavailable;
      send.disabled = unavailable || sending;
    }
  }

  async function submit(event) {
    event.preventDefault();
    if (sending || loading || unavailable) return;
    sendStatus.textContent = '';
    sending = true;
    const body = new FormData(form);
    text.disabled = send.disabled = older.disabled = refresh.disabled = true;
    try {
      requestId ??= crypto.randomUUID();
      body.set('request_id', requestId);
      const response = await fetch(endpoint, {
        method: 'POST', body,
        headers: {Accept: 'application/json', 'X-CSRFToken': form.elements.csrfmiddlewaretoken.value},
      });
      if (denied(response)) return;
      if (response.status === 400) {
        const {errors} = await response.json();
        sendStatus.textContent = Object.values(errors).flat().map(error => error.message).join(' ');
        return;
      }
      if (!response.ok) throw new Error('Unable to send comment');
      form.reset();
      requestId = undefined;
      await load();
    } catch {
      sendStatus.textContent = '留言未能送出，請再試一次。';
    } finally {
      sending = false;
      text.disabled = send.disabled = older.disabled = refresh.disabled = unavailable;
    }
  }

  text.addEventListener('input', () => { requestId = undefined; });
  older.addEventListener('click', () => load(true));
  refresh.addEventListener('click', () => load());
  form.addEventListener('submit', submit);

  if (dialog?.showModal) {
    const home = board.parentElement;
    const close = dialog.querySelector('[data-comments-close]');
    expand.hidden = false;
    expand.addEventListener('click', () => {
      if (dialog.open) return;
      expand.hidden = true;
      dialog.append(board);
      dialog.showModal();
      close.focus();
    });
    close.addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
      home.insertBefore(board, dialog);
      expand.hidden = false;
      expand.focus({preventScroll: true});
    });
  }
  void load();
})();
