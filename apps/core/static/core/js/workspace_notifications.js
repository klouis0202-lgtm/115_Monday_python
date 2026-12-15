const notificationPanel = document.querySelector("[data-workspace-notifications]");

if (notificationPanel) {
  const endpoint = notificationPanel.dataset.workspaceNotifications;
  const status = notificationPanel.querySelector("[data-notification-status]");
  const items = notificationPanel.querySelector("[data-notification-items]");
  const unreadDot = notificationPanel.querySelector("[data-unread-dot]");
  const unreadLabel = notificationPanel.querySelector("[data-unread-label]");
  const csrf = notificationPanel.querySelector("[name=csrfmiddlewaretoken]").value;
  let loading = false;

  function showUnread(unread) {
    unreadDot.hidden = !unread;
    unreadLabel.hidden = !unread;
  }

  async function notificationRequest(options) {
    const response = await fetch(endpoint, options);
    if (!response.ok) throw new Error("Notification request failed");
    return response.json();
  }

  function renderNotification(notification) {
    const row = document.createElement("li");
    row.className = "space-y-1 py-3";
    const summary = document.createElement(notification.url ? "a" : "p");
    summary.className = "block break-words";
    if (notification.url) {
      summary.href = notification.url;
      summary.classList.add("theme-accent", "hover:underline");
    }
    summary.textContent = notification.summary;
    const date = document.createElement("p");
    date.className = "text-xs theme-muted";
    date.textContent = notification.date;
    row.append(summary, date);
    return row;
  }

  notificationPanel.addEventListener("toggle", async () => {
    if (!notificationPanel.open || loading) return;
    loading = true;
    items.replaceChildren();
    status.textContent = "正在載入通知…";
    try {
      const data = await notificationRequest();
      showUnread(data.unread);
      if (!notificationPanel.open) return;
      items.replaceChildren(...data.items.map(renderNotification));
      status.textContent = data.items.length ? "" : "目前沒有通知。";
      const unreadItems = data.items.filter(notification => notification.unread);
      if (unreadItems.length) {
        const body = new URLSearchParams();
        unreadItems.forEach(notification => body.append("ids", notification.id));
        const result = await notificationRequest({ method: "POST", headers: { "X-CSRFToken": csrf }, body });
        showUnread(result.unread);
      }
    } catch {
      status.textContent = "暫時無法更新通知，請重新開啟再試。";
    } finally {
      loading = false;
    }
  });
}
