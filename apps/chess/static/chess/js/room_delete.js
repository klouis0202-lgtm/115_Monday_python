(() => {
  const root = document.querySelector('[data-deletion]'); if (!root) return;
  const dialog = root.querySelector('[data-delete-dialog]'), select = dialog.querySelector('select');
  const title = dialog.querySelector('[data-dialog-title]'), message = dialog.querySelector('[data-dialog-message]');
  const error = dialog.querySelector('[data-dialog-error]'), confirm = dialog.querySelector('[data-confirm]');
  const status = root.querySelector('[data-delete-status]'); let kind = '', busy = false, deleting = false, generation = 0;
  function explain() {
    const option = select.selectedOptions[0];
    message.textContent = option ? `確定刪除「${option.textContent}」？${kind === 'room' ? '房間、對局、共享棋譜及房內試煉將無法再開啟。' : '群組將被刪除，房間會保留並解除群組歸屬。'}` : '沒有可刪除的項目。';
    confirm.disabled = !option || busy;
  }
  async function open(type) {
    const request = ++generation;
    kind = type; busy = true; error.textContent = ''; status.textContent = ''; select.replaceChildren();
    title.textContent = type === 'room' ? '刪除房間' : '刪除群組'; message.textContent = '正在載入可選項目…'; confirm.disabled = true; dialog.showModal();
    try {
      let page = 1, last = 1;
      do {
        const url = new URL(type === 'room' ? root.dataset.roomOptions : root.dataset.groupOptions, location.href); url.searchParams.set('page', page);
        const response = await fetch(url, {headers: {'Accept': 'application/json'}});
        if (request !== generation) return;
        if (response.status === 401) { location.href = root.dataset.login + '?next=' + encodeURIComponent(location.pathname + location.search); return; }
        if (!response.ok) throw new Error();
        const data = await response.json();
        if (request !== generation) return;
        for (const item of data.items) { const option = document.createElement('option'); option.value = item.id; option.textContent = item.name; select.append(option); }
        last = data.total_pages; page++;
      } while (page <= last);
      if (type === 'group' && root.dataset.currentGroup) select.value = root.dataset.currentGroup;
      busy = false; explain();
    } catch (_) { if (request === generation) { busy = false; message.textContent = ''; error.textContent = '無法載入選項，請關閉後重試。'; } }
  }
  root.querySelector('[data-delete-room]').addEventListener('click', () => open('room'));
  root.querySelector('[data-delete-group]').addEventListener('click', () => open('group'));
  root.querySelector('[data-cancel]').addEventListener('click', () => { if (!deleting) dialog.close(); });
  dialog.addEventListener('cancel', event => { if (deleting) event.preventDefault(); });
  dialog.addEventListener('close', () => { generation++; });
  select.addEventListener('change', explain);
  confirm.addEventListener('click', async () => {
    if (!select.value || busy) return;
    busy = true; deleting = true; confirm.disabled = true; error.textContent = '';
    const id = select.value, url = (kind === 'room' ? root.dataset.roomDelete : root.dataset.groupDelete).replace('/0/', `/${id}/`);
    try {
      const response = await fetch(url, {method: 'POST', headers: {'X-CSRFToken': root.querySelector('[name=csrfmiddlewaretoken]').value, 'Accept': 'application/json'}, mode: 'same-origin'});
      if (response.status === 401) { location.href = root.dataset.login + '?next=' + encodeURIComponent(location.pathname + location.search); return; }
      if (!response.ok) throw new Error();
      dialog.close();
      if (kind === 'group' && id === root.dataset.currentGroup) { location.href = root.dataset.groupList; return; }
      status.textContent = '刪除成功。'; document.querySelector('[data-room-list]').dispatchEvent(new Event('rooms:refresh'));
    } catch (_) { error.textContent = '刪除失敗，請稍後再試。'; }
    finally { busy = false; deleting = false; explain(); }
  });
})();
