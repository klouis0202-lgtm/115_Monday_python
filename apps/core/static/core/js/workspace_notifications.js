const notificationPanel = document.querySelector("[data-workspace-notifications]");

if (notificationPanel) {
  const endpoint = notificationPanel.dataset.workspaceNotifications;
  const status = notificationPanel.querySelector("[data-notification-status]");
  const items = notificationPanel.querySelector("[data-notification-items]");
  const unreadDot = notificationPanel.querySelector("[data-unread-dot]");
  const unreadLabel = notificationPanel.querySelector("[data-unread-label]");
  const csrf = notificationPanel.querySelector("[name=csrfmiddlewaretoken]").value;
  let loading = false;
  let checking = false;
  let statusGeneration = 0;

  function showUnread(unread) {
    unreadDot.hidden = !unread;
    unreadLabel.hidden = !unread;
  }

  async function notificationRequest(options, url = endpoint) {
    const response = await fetch(url, options);
    if (!response.ok) throw new Error("Notification request failed");
    return response.json();
  }

  function renderNotification(notification) {
    const row = document.createElement("li");
    row.className = "space-y-1 py-3";
    const summary = document.createElement(notification.url ? "a" : "button");
    summary.className = "workspace-notification-action";
    if (notification.url) {
      summary.href = notification.url;
    } else {
      summary.type = "button";
    }
    const label = document.createElement("span");
    label.textContent = notification.summary;
    const readLabel = document.createElement("span");
    readLabel.className = "sr-only";
    summary.append(label, readLabel);
    const date = document.createElement("p");
    date.className = "text-xs theme-muted";
    date.textContent = notification.date;
    row.append(summary, date);

    function updateReadState() {
      row.dataset.notificationState = notification.unread ? "unread" : "read";
      readLabel.textContent = notification.unread ? "（未讀）" : "（已讀）";
      if (!notification.url) summary.setAttribute("aria-disabled", String(!notification.unread));
    }

    let acknowledging = false;
    async function acknowledge() {
      if (!notification.unread || acknowledging) return;
      acknowledging = true;
      const generation = ++statusGeneration;
      const body = new URLSearchParams();
      if (notification.version) {
        body.append("versions", `${notification.id}:${notification.version}`);
      } else {
        body.append("ids", notification.id);
      }
      try {
        const result = await notificationRequest({
          method: "POST", headers: { "X-CSRFToken": csrf }, body, keepalive: true,
        });
        if (result.marked_read) {
          notification.unread = false;
          updateReadState();
        }
        if (generation !== statusGeneration) return;
        showUnread(result.unread);
        if (!result.marked_read && notificationPanel.open) void loadPanel();
      } catch {
        status.textContent = "暫時無法標記已讀，請再試一次。";
      } finally {
        acknowledging = false;
      }
    }

    updateReadState();
    summary.addEventListener("click", acknowledge);
    if (notification.url) {
      summary.addEventListener("auxclick", event => {
        if (event.button === 1) void acknowledge();
      });
    }
    return row;
  }

  async function loadPanel() {
    if (!notificationPanel.open || loading) return;
    loading = true;
    const generation = ++statusGeneration;
    items.replaceChildren();
    status.textContent = "正在載入通知…";
    try {
      const data = await notificationRequest();
      if (generation === statusGeneration) showUnread(data.unread);
      if (!notificationPanel.open) return;
      items.replaceChildren(...data.items.map(renderNotification));
      status.textContent = data.items.length ? "" : "目前沒有通知。";
    } catch {
      status.textContent = "暫時無法更新通知，請重新開啟再試。";
    } finally {
      loading = false;
    }
  }

  async function refreshUnread() {
    if (document.hidden || loading || checking) return;
    checking = true;
    const generation = statusGeneration;
    try {
      const data = await notificationRequest(undefined, `${endpoint}?status=1`);
      if (generation === statusGeneration) showUnread(data.unread);
    } catch {
      // Keep the last known status until the next refresh succeeds.
    } finally {
      checking = false;
    }
  }

  notificationPanel.addEventListener("toggle", loadPanel);
  window.addEventListener("pageshow", event => {
    if (!event.persisted) return;
    if (notificationPanel.open) void loadPanel();
    else void refreshUnread();
  });
  setInterval(refreshUnread, 15000);
  document.addEventListener("visibilitychange", refreshUnread);
}
