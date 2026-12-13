function connectWS() {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${location.host}/api/v1/events`);
  const badge = document.getElementById("conn_badge");

  ws.onopen = () => {
    badge.textContent = "Online";
    badge.style.color = "#3fb950";
  };

  ws.onclose = () => {
    badge.textContent = "Reconnecting...";
    badge.style.color = "#f85149";
    setTimeout(connectWS, 2000);
  };

  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.type === "init") {
      buildLayout(msg.data.settings);
      syncSelectors(msg.data.settings);
      updateTelemetry(msg.data.telemetry || {});
      for (const [tag, txt] of Object.entries(msg.data.frames || {})) {
        updateFrame(tag, txt);
      }
    } else if (msg.type === "telemetry") {
      updateTelemetry(msg.data);
    } else if (msg.type === "frame_update") {
      updateFrame(msg.data.tag, msg.data.content);
    } else if (msg.type === "settings_update") {
      syncSelectors(msg.data);
    }
  };
}

connectWS();
