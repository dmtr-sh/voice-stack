import html
import json
import os
import time

def _short_name(name: str, max_len: int = 14) -> str:
    s = str(name or "-").strip().split("/")[-1]
    return s if len(s) <= max_len else s[: max_len - 2] + ".."

def _fmt_num(val: int | None) -> str:
    if val is None:
        return "-"
    if val >= 10000:
        return f"{round(val / 1000, 1)}s"
    return str(int(val))

class ProfilingTableBuilder:
    HEADERS = [
        "Turn", "Lang", "ASR Mod", "LLM Mod", "TTS Mod",
        "WEB", "ASR ms", "ASR CPU", "LLM ms", "LLM CPU",
        "TTS ms", "TTS CPU", "Total", "Bottl."
    ]

    def __init__(self, max_rows: int = 40, log_path: str = "logs/profiling.log"):
        self.max_rows = max_rows
        self.log_path = log_path
        self.rows: list[dict] = []

    def reset(self):
        self.rows.clear()
        self._write_log_header("STATS RESET")

    def add_turn(
        self,
        turn_num: int,
        turn_data: dict[str, tuple[int, int]],
        cfg_lang: str = "auto",
        det_lang: str = "ru",
        models: dict[str, str] | None = None,
        search_status: str = "OFF",
        is_omni: bool = False,
    ):
        if not turn_data:
            return
        m = models or {}
        timed_stages = {k: v for k, v in turn_data.items() if k in ("asr", "search", "llm", "tts") and v[0] > 0}
        total_w = sum(v[0] for v in timed_stages.values())
        bn_stage = "omni" if is_omni else (max(timed_stages.items(), key=lambda x: x[1][0])[0] if timed_stages else "-")

        s_ms = turn_data.get("search", (0, 0))[0]
        web_cell = "->" if is_omni else (f"{search_status}:{_fmt_num(s_ms)}" if search_status != "OFF" else "OFF")

        row = {
            "turn": str(turn_num),
            "lang": f"{cfg_lang}/{det_lang}",
            "m_asr": "lfm3 ->" if is_omni else _short_name(m.get("asr", "-"), 10),
            "m_llm": "-> OMNI ->" if is_omni else _short_name(m.get("llm", "-"), 16),
            "m_tts": "-> lfm3" if is_omni else _short_name(m.get("tts", "-"), 10),
            "web": web_cell,
            "asr_w": _fmt_num(turn_data["asr"][0]) if "asr" in turn_data else "-",
            "asr_c": _fmt_num(turn_data["asr"][1]) if "asr" in turn_data else "-",
            "llm_w": "->" if is_omni else (_fmt_num(turn_data["llm"][0]) if "llm" in turn_data else "-"),
            "llm_c": "->" if is_omni else (_fmt_num(turn_data["llm"][1]) if "llm" in turn_data else "-"),
            "tts_w": "->" if is_omni else (_fmt_num(turn_data["tts"][0]) if "tts" in turn_data else "-"),
            "tts_c": "->" if is_omni else (_fmt_num(turn_data["tts"][1]) if "tts" in turn_data else "-"),
            "total": _fmt_num(total_w),
            "bn": bn_stage.upper(),
        }
        self.rows.append(row)
        if len(self.rows) > self.max_rows:
            self.rows = self.rows[-self.max_rows :]
        self._append_row_to_file(row)

    def _write_log_header(self, note: str = ""):
        os.makedirs(os.path.dirname(self.log_path) or ".", exist_ok=True)
        widths = [4, 9, 10, 16, 10, 10, 7, 7, 7, 7, 7, 7, 7, 6]
        hdr = " | ".join(h.ljust(w) for h, w in zip(self.HEADERS, widths))
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(f"\n=== [{time.strftime('%Y-%m-%d %H:%M:%S')}] {note} ===\n{hdr}\n{'-' * len(hdr)}\n")

    def _append_row_to_file(self, r: dict):
        if not os.path.exists(self.log_path) or os.path.getsize(self.log_path) == 0:
            self._write_log_header("SESSION START")
        widths = [4, 9, 10, 16, 10, 10, 7, 7, 7, 7, 7, 7, 7, 6]
        vals = [
            r["turn"], r["lang"], r["m_asr"], r["m_llm"], r["m_tts"], r["web"],
            r["asr_w"], r["asr_c"], r["llm_w"], r["llm_c"], r["tts_w"], r["tts_c"],
            r["total"], r["bn"]
        ]
        line = " | ".join(str(v).ljust(w) for v, w in zip(vals, widths))
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def render_json(self) -> str:
        return json.dumps({"headers": self.HEADERS, "rows": self.rows}, ensure_ascii=False)

    def render_html(self) -> str:
        if not self.rows:
            return '<div style="color:#8b949e;padding:6px;">Waiting for first turn...</div>'
        ths = "".join(f"<th>{html.escape(h)}</th>" for h in self.HEADERS)
        trs = []
        for r in self.rows:
            bn = r["bn"].lower()
            cells = [
                (r["turn"], False), (r["lang"], False),
                (r["m_asr"], False), (r["m_llm"], False), (r["m_tts"], False),
                (r["web"], bn == "search"),
                (r["asr_w"], bn == "asr"), (r["asr_c"], bn == "asr"),
                (r["llm_w"], bn == "llm"), (r["llm_c"], bn == "llm"),
                (r["tts_w"], bn == "tts"), (r["tts_c"], bn == "tts"),
                (r["total"], False), (r["bn"], True),
            ]
            tds = "".join(
                f'<td class="{"bn-cell" if is_bn else ""}">{html.escape(str(val))}</td>'
                for val, is_bn in cells
            )
            trs.append(f"<tr>{tds}</tr>")
        return f'<table class="prof-tbl"><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table>'
