import asyncio
from textual.app import App, ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Button, Footer, Header, Input, Select
from tui.network import AssistantClientNet
from tui.panels import BottomSendBar, StageControlPanel, TopControlPanel
from tui.sync import SELECT_MAP, apply_settings_to_ui
from tui.widgets import RichFrameWidget, StatusBarWidget, TaggedFrameWidget

class VoiceTUI(App):
    CSS = """
    Screen { layout: vertical; }
    .ctrl_row { height: 3; padding: 0 1; background: $boost; align: left middle; }
    .ctrl_row Button { margin-right: 1; min-width: 4; }
    .ctrl_row Select { width: 15; margin-right: 1; }
    #main_cols { height: 1fr; }
    StatusBarWidget { height: 3; border: solid $accent; padding: 0 1; }
    TaggedFrameWidget { border: solid $primary; }
    #send_bar { height: 3; padding: 0 1; background: $surface; align: left middle; }
    #send_tag { width: 15; margin-right: 1; }
    #send_mode { width: 13; margin-right: 1; }
    #send_text { width: 1fr; margin-right: 1; }
    """

    BINDINGS = [
        ("f1", "set_input('voice')", "F1: Voice"),
        ("f2", "set_input('asr_raw')", "F2: ASR_RAW"),
        ("f3", "set_input('asr_text')", "F3: ASR_TEXT"),
        ("f4", "toggle_omni", "F4: Omni/3-Stage"),
        ("f5", "toggle_search", "F5: Search"),
    ]

    def __init__(self, base_url: str):
        super().__init__()
        self.net = AssistantClientNet(base_url)
        self.status_bars: dict[str, StatusBarWidget] = {}
        self.frame_widgets: dict = {}
        self.layout_cfg: dict = {}
        self._syncing = False
        self._last_applied: dict = {}

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield TopControlPanel(classes="ctrl_row")
        yield StageControlPanel(classes="ctrl_row")
        with Horizontal(id="main_cols"):
            yield VerticalScroll(id="left_col")
            yield VerticalScroll(id="right_col")
        yield BottomSendBar(id="send_bar")
        yield Footer()

    async def on_mount(self):
        asyncio.create_task(self.net.listen_events(self._handle_ws_event))

    async def _build_layout(self, settings: dict):
        layout = settings.get("ui_layout", {})
        if layout == self.layout_cfg:
            return
        self.layout_cfg = layout
        left, right = self.query_one("#left_col", VerticalScroll), self.query_one("#right_col", VerticalScroll)
        await left.remove_children()
        await right.remove_children()
        self.status_bars.clear()
        self.frame_widgets.clear()
        left.styles.width = f"{layout.get('left_width_pct', 68)}%"
        right.styles.width = f"{layout.get('right_width_pct', 32)}%"

        for container, key in ((left, "left_column"), (right, "right_column")):
            for item in layout.get(key, []):
                if item.get("type") == "status_bar":
                    sb = StatusBarWidget(item["id"], item.get("title", item["id"]))
                    self.status_bars[item["id"]] = sb
                    await container.mount(sb)
                elif item.get("type") == "frame":
                    cls = RichFrameWidget if item["tag"] == "profiling_table" else TaggedFrameWidget
                    fr = cls(item["tag"], item.get("title", item["tag"]), item.get("height", 6))
                    self.frame_widgets[item["tag"]] = fr
                    await container.mount(fr)

    async def _handle_ws_event(self, msg: dict):
        mtype, data = msg.get("type"), msg.get("data", {})
        if mtype == "init":
            await self._build_layout(data.get("settings", {}))
            self._sync_selectors(data.get("settings", {}))
            for k, v in data.get("telemetry", {}).items():
                if k in self.status_bars:
                    self.status_bars[k].update_data(v)
            for tag, txt in data.get("frames", {}).items():
                if tag in self.frame_widgets:
                    self.frame_widgets[tag].set_content(txt)
        elif mtype == "telemetry":
            for k, v in data.items():
                if k in self.status_bars:
                    self.status_bars[k].update_data(v)
        elif mtype == "frame_update" and data.get("tag") in self.frame_widgets:
            self.frame_widgets[data["tag"]].set_content(data.get("content", ""))
        elif mtype == "settings_update":
            self._sync_selectors(data)

    def _sync_selectors(self, settings: dict):
        self._syncing = True
        apply_settings_to_ui(self, settings)
        self.call_after_refresh(lambda: setattr(self, "_syncing", False))

    async def action_set_input(self, mode: str):
        await self.net.patch_active("input_mode", mode)

    async def action_toggle_omni(self):
        await self.net.patch_active("omni_passthrough", not bool(self._last_applied.get("omni_passthrough", False)))

    async def action_toggle_search(self):
        await self.net.patch_active("search", not bool(self._last_applied.get("search", False)))

    async def on_button_pressed(self, event: Button.Pressed):
        bid = event.button.id or ""
        if bid in ("btn_interrupt", "btn_pause", "btn_resume"):
            await self.net.send_command(bid.removeprefix("btn_"))
        elif bid.startswith("btn_rep_"):
            await self.net.replay_stage(bid.removeprefix("btn_rep_"))
        elif bid.startswith("btn_abt_"):
            await self.net.abort_stage(bid.removeprefix("btn_abt_"))
        elif bid == "btn_discover":
            await self.net.discover_models(str(self.query_one("#sel_brain", Select).value))
        elif bid == "btn_reset_prof":
            await self.net.reset_profiler()
        elif bid == "btn_send":
            tag = self.query_one("#send_tag", Input).value.strip() or "in_llm"
            mode = str(self.query_one("#send_mode", Select).value)
            inp = self.query_one("#send_text", Input)
            if inp.value.strip():
                await self.net.send_frame(tag, inp.value, mode)
                inp.value = ""

    async def on_select_changed(self, event: Select.Changed):
        if self._syncing or event.value == Select.BLANK:
            return
        sid = event.select.id
        if sid == "sel_mon":
            val_bool = event.value == "true"
            if self._last_applied.get("mon_enabled") != val_bool:
                self._last_applied["mon_enabled"] = val_bool
                await self.net.patch_section("monitoring", {"enabled": val_bool})
            return
        if sid == "sel_asr_rate":
            val_bool = event.value == "true"
            if self._last_applied.get("asr_preset_16k") != val_bool:
                self._last_applied["asr_preset_16k"] = val_bool
                await self.net.patch_section("audio", {"asr_preset_16k": val_bool})
            return
        if sid in SELECT_MAP:
            key, parser = SELECT_MAP[sid]
            parsed = parser(event.value)
            if self._last_applied.get(key) != parsed:
                self._last_applied[key] = parsed
                await self.net.patch_active(key, parsed)

    async def on_tagged_frame_widget_frame_submitted(self, event: TaggedFrameWidget.FrameSubmitted):
        await self.net.send_frame("in_asr" if event.tag == "asr_raw" else "in_llm", event.text, "replace")
