import json
from rich.text import Text
from textual.containers import Vertical
from textual.widgets import DataTable

class RichFrameWidget(Vertical):
    def __init__(self, tag: str, title: str, height: int = 8):
        super().__init__(id=f"fr_{tag}")
        self.tag = tag
        self.border_title = f"{title} [{tag}]"
        self.styles.height = height
        self.styles.border = ("solid", "dodgerblue")
        self.table = DataTable(zebra_stripes=True, cursor_type="row")
        self._cols_added = False

    def compose(self):
        yield self.table

    def set_editable(self, editable: bool):
        pass

    def set_content(self, raw_json: str):
        try:
            payload = json.loads(raw_json)
        except Exception:
            return
        headers = payload.get("headers", [])
        rows = payload.get("rows", [])
        if not self._cols_added and headers:
            self.table.add_columns(*headers)
            self._cols_added = True

        self.table.clear(columns=False)
        for r in rows:
            bn = r.get("bn", "").lower()
            cells_spec = [
                (r["turn"], False), (r["lang"], False),
                (r["m_asr"], False), (r["m_llm"], False), (r["m_tts"], False),
                (r["web"], bn == "search"),
                (r["asr_w"], bn in ("asr", "omni")), (r["asr_c"], bn in ("asr", "omni")),
                (r["llm_w"], bn == "llm"), (r["llm_c"], bn == "llm"),
                (r["tts_w"], bn == "tts"), (r["tts_c"], bn == "tts"),
                (r["total"], False), (r["bn"], True),
            ]
            styled_row = [
                Text(str(val), style="bold red") if is_bn else Text(str(val))
                for val, is_bn in cells_spec
            ]
            self.table.add_row(*styled_row)
        if rows:
            self.table.move_cursor(row=len(rows) - 1, animate=False)

