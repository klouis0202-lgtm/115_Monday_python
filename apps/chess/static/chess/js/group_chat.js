(() => {
  const chat = document.querySelector('[data-group-chat]');
  if (!chat) return;

  const field = name => chat.querySelector(`[data-chat-${name}]`);
  const form = field('form');
  const text = field('text');
  const image = field('image');
  const send = field('send');
  const older = field('older');
  const log = field('log');
  const loadStatus = field('load-status');
  const sendStatus = field('send-status');
  const expand = field('expand');
  const dialog = document.querySelector('[data-chat-dialog]');
  const endpoint = new URL(chat.dataset.url, location.href);
  const dateFormat = new Intl.DateTimeFormat('zh-TW', {
    month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Taipei',
  });

  let firstId;
  let lastId;
  let requestId;
  let polling;
  let loading = false;
  let sending = false;
  let revoked = false;

  function revoke() {
    revoked = true;
    clearInterval(polling);
    log.replaceChildren();
    older.hidden = true;
    text.disabled = image.disabled = send.disabled = true;
    loadStatus.textContent = '你目前無法存取這個群組的聊天。';
    sendStatus.textContent = '';
  }

  function render(message) {
    const entry = document.createElement('li');
    const header = document.createElement('div');
    header.className = 'group-chat-meta';
    const avatar = document.createElement('span');
    avatar.className = 'group-chat-avatar';
    avatar.setAttribute('aria-hidden', 'true');
    avatar.textContent = '♟';
    if (message.avatar_url === `${endpoint.pathname}${message.id}/avatar/`) {
      const photo = document.createElement('img');
      photo.alt = '';
      photo.loading = 'lazy';
      photo.addEventListener('error', () => photo.remove());
      photo.src = message.avatar_url;
      avatar.append(photo);
    }
    const author = document.createElement('strong');
    author.textContent = message.author;
    const time = document.createElement('time');
    time.dateTime = message.created_at;
    time.textContent = dateFormat.format(new Date(message.created_at));
    header.append(avatar, author, time);
    entry.append(header);
    if (message.text) {
      const body = document.createElement('p');
      body.className = 'group-chat-text';
      body.textContent = message.text;
      entry.append(body);
    }
    if (message.image_url) {
      const media = new URL(message.image_url, endpoint);
      if (media.origin === endpoint.origin && media.pathname === `${endpoint.pathname}${message.id}/image/`) {
        const attachment = document.createElement('img');
        attachment.src = media.pathname;
        attachment.alt = `${message.author} 傳送的圖片`;
        attachment.loading = 'lazy';
        entry.append(attachment);
      }
    }
    return entry;
  }

  async function load(earlier = false, force = false) {
    if (loading || revoked || (!force && !earlier && document.hidden)) return;
    if (earlier && !firstId) return;
    loading = true;
    older.disabled = true;
    const cursor = earlier ? firstId : lastId;
    const url = new URL(endpoint);
    if (cursor) url.searchParams.set(earlier ? 'before' : 'after', cursor);
    try {
      const response = await fetch(url, {headers: {Accept: 'application/json'}});
      if (revoked) return;
      if (response.status === 404 || response.status === 401 || response.status === 403 || response.redirected) {
        revoke();
        return;
      }
      if (!response.ok) throw new Error('Chat request failed');
      const {items, more} = await response.json();
      if (revoked) return;
      const atBottom = log.scrollHeight - log.clientHeight - log.scrollTop < 48;
      const previousHeight = log.scrollHeight;
      if (items.length) {
        const entries = items.map(render);
        if (earlier) {
          log.prepend(...entries);
          log.scrollTop += log.scrollHeight - previousHeight;
        } else {
          log.append(...entries);
          if (!cursor || atBottom) log.scrollTop = log.scrollHeight;
          lastId = items.at(-1).id;
        }
        if (earlier || !firstId) firstId = items[0].id;
      }
      if (earlier || !cursor) older.hidden = !more;
      loadStatus.textContent = firstId ? '' : '目前還沒有訊息。';
    } catch {
      if (!revoked) loadStatus.textContent = '暫時無法讀取訊息，系統會自動重試。';
    } finally {
      loading = false;
      older.disabled = revoked;
    }
  }

  async function submit(event) {
    event.preventDefault();
    if (sending || revoked) return;
    sendStatus.textContent = '';
    const data = new FormData(form);
    try {
      requestId ??= crypto.randomUUID();
      data.set('request_id', requestId);
      sending = true;
      text.disabled = image.disabled = send.disabled = true;
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {Accept: 'application/json', 'X-CSRFToken': form.elements.csrfmiddlewaretoken.value},
        body: data,
      });
      if (revoked) return;
      if (response.status === 404 || response.status === 401 || response.redirected) {
        revoke();
        return;
      }
      if (response.status === 400) {
        const {errors} = await response.json();
        sendStatus.textContent = Object.values(errors).flat().map(error => error.message).join(' ');
        return;
      }
      if (!response.ok) throw new Error('Chat send failed');
      form.reset();
      requestId = undefined;
      await load(false, true);
    } catch {
      if (!revoked) sendStatus.textContent = '訊息未能送出，請再試一次。';
    } finally {
      sending = false;
      text.disabled = image.disabled = send.disabled = revoked;
    }
  }

  text.addEventListener('input', () => { requestId = undefined; });
  image.addEventListener('change', () => { requestId = undefined; });
  older.addEventListener('click', () => load(true));
  form.addEventListener('submit', submit);
  document.addEventListener('visibilitychange', () => load());

  if (dialog?.showModal) {
    const home = chat.parentElement;
    const close = dialog.querySelector('[data-chat-close]');
    let inlineScrollTop;
    let expandedScrollTop;
    let returnScrollTop;
    expand.hidden = false;
    expand.addEventListener('click', () => {
      if (dialog.open) return;
      inlineScrollTop = log.scrollTop;
      dialog.append(chat);
      expand.hidden = true;
      dialog.showModal();
      log.scrollTop = inlineScrollTop;
      expandedScrollTop = log.scrollTop;
      close.focus({preventScroll: true});
    });
    function closeChat() {
      const currentScrollTop = log.scrollTop;
      returnScrollTop = currentScrollTop === expandedScrollTop ? inlineScrollTop : currentScrollTop;
      dialog.close();
    }
    close.addEventListener('click', closeChat);
    dialog.addEventListener('cancel', event => {
      event.preventDefault();
      closeChat();
    });
    dialog.addEventListener('close', () => {
      home.insertBefore(chat, dialog);
      expand.hidden = false;
      log.scrollTop = returnScrollTop;
      expand.focus({preventScroll: true});
    });
  }

  polling = setInterval(load, 4000);
  void load();
})();
