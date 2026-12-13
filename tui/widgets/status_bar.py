from textual.widgets import Static

class StatusBarWidget(Static):
    def __init__(self, status_id: str, title: str):
        super().__init__(id=f"sb_{status_id}")
        self.status_id = status_id
        self.base_title = title
        self.border_title = f"[ ] {title}" if status_id == "audio_in" else title
        self.update("Waiting for data...")

    def set_source_active(self, active: bool):
        if self.status_id == "audio_in":
            self.border_title = f"[{'✔' if active else ' '}] {self.base_title}"
            self.styles.border = ("double", "green") if active else ("solid", "dodgerblue")

    def update_data(self, data: dict):
        sid = self.status_id
        if sid == "api_stats":
            txt = f"Requests: {data.get('total_requests', 0)} | Errors: {data.get('errors', 0)} | WS: {data.get('ws_clients', 0)} | {data.get('last_endpoint', '-')} ({data.get('last_latency_ms', 0)} ms)"
        elif sid == "audio_in":
            lvl, thr = data.get("level", 0), data.get("threshold", 1)
            ok = "YES" if data.get("approved") else "no"
            rate_val = data.get("rate", 16000)
            rate_khz = f"{rate_val / 1000:.0f}kHz" if rate_val % 1000 == 0 else f"{rate_val / 1000:.1f}kHz"
            bar = "█" * min(18, int(lvl / max(1, thr) * 9))
            txt = f"[{data.get('state', 'idle').upper()} | {rate_khz}] {lvl}/{thr} [{bar:<18}] | Approved: {ok} | {data.get('chunk_bytes', 0)} B"
        elif sid == "session_metrics":
            txt = f"Uptime: {data.get('uptime_sec', 0)} s | Turns: {data.get('turns', 0)} | Audio: in={data.get('in_dev')} / out={data.get('out_dev')}"
        elif sid == "sys_resources":
            txt = data.get("summary", "Collecting metrics...")
        else:
            txt = f"State: {data.get('state', 'idle')} | Model: {data.get('model', '-')} | {data.get('speed', '-')} | {data.get('elapsed_ms', 0)} ms"
        self.update(txt)
