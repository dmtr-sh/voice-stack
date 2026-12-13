from core.prof_table import ProfilingTableBuilder
from core.state import CoreState
from core.sys_monitor import SystemResourceMonitor

class SystemProfiler:
    def __init__(self, state: CoreState):
        self.state = state
        self.last_turn: dict[str, tuple[int, int]] = {}
        self.last_meta: dict[str, str] = {}
        self.totals: dict[str, list[tuple[int, int]]] = {"asr": [], "search": [], "llm": [], "tts": []}
        self.table = ProfilingTableBuilder(max_rows=40, log_path="logs/profiling.log")
        self.sys_monitor = SystemResourceMonitor(state)
        self._turn_seq = 0

    def start_turn(self):
        self.last_turn = {}
        self.last_meta = {}

    def finish_turn(self, cfg_lang: str = "auto", det_lang: str = "ru", models: dict[str, str] | None = None, is_omni: bool = False):
        if not self.last_turn:
            return
        self._turn_seq += 1
        self.table.add_turn(self._turn_seq, self.last_turn, cfg_lang, det_lang, models, self.last_meta.get("search", "OFF"), is_omni=is_omni)
        self._publish_table()

    def reset(self) -> dict:
        self.last_turn.clear()
        self.last_meta.clear()
        self.totals = {"asr": [], "search": [], "llm": [], "tts": []}
        self.table.reset()
        self._turn_seq = 0
        self.state.update_frame("profiling_last", "Stats reset.", mode="replace")
        self.state.update_frame("profiling_total", "Stats reset.", mode="replace")
        self._publish_table()
        self.state.log_system("Profiling stats reset")
        return {"status": "ok", "message": "profiler_reset"}

    def record_stage(self, stage: str, wall_ms: int, cpu_ms: int = 0, meta: str = ""):
        self.last_turn[stage] = (wall_ms, cpu_ms)
        if meta:
            self.last_meta[stage] = meta
        if stage != "search" or meta != "OFF":
            self.totals.setdefault(stage, []).append((wall_ms, cpu_ms))
        self._publish_last()
        self._publish_total()

    def _publish_table(self):
        self.state.update_frame("profiling_table", self.table.render_json(), mode="replace")
        self.state.update_frame("profiling_table_html", self.table.render_html(), mode="replace")

    def _render_block(self, title_line: str, items: dict[str, tuple[int, int]], extra: dict[str, str] | None = None) -> str:
        total_wall = max(1, sum(v[0] for v in items.values()))
        lines = [title_line]
        for st in ("asr", "search", "llm", "tts"):
            if st not in items:
                continue
            w_ms, c_ms = items[st]
            if st == "search" and self.last_meta.get("search") == "OFF" and extra is None:
                lines.append("WEB : OFF")
                continue
            pct = round(w_ms * 100 / total_wall)
            bar = "█" * max(1, round(pct / 10))
            lbl = "WEB" if st == "search" else st.upper()
            suffix = f" | {extra[st]}" if extra and st in extra else ""
            lines.append(f"{lbl:<4}: {w_ms:>5} ms ({pct:>2}%) | CPU {c_ms:>4} ms {bar}{suffix}")
        return "\n".join(lines)

    def _publish_last(self):
        active = {k: v for k, v in self.last_turn.items() if not (k == "search" and self.last_meta.get("search") == "OFF")}
        if not active:
            return
        total_wall = max(1, sum(v[0] for v in active.values()))
        bn_stage, (bn_wall, bn_cpu) = max(active.items(), key=lambda x: x[1][0])
        bn_lbl = "WEB" if bn_stage == "search" else bn_stage.upper()
        header = f"Bottleneck: {bn_lbl} ({bn_wall} ms, {round(bn_wall * 100 / total_wall)}% | CPU {bn_cpu} ms)"
        self.state.update_frame("profiling_last", self._render_block(header, self.last_turn), mode="replace")

    def _publish_total(self):
        agg, extra, turns = {}, {}, 0
        for st in ("asr", "search", "llm", "tts"):
            vals = self.totals.get(st, [])
            if vals:
                if st != "search":
                    turns = max(turns, len(vals))
                s_w, s_c = sum(w for w, _ in vals), sum(c for _, c in vals)
                agg[st] = (s_w, s_c)
                extra[st] = f"avg {int(s_w / len(vals))} ms ({len(vals)})"
        if not agg:
            return
        total_w = max(1, sum(v[0] for v in agg.values()))
        bn_stage, (bn_w, _) = max(agg.items(), key=lambda x: x[1][0])
        bn_lbl = "WEB" if bn_stage == "search" else bn_stage.upper()
        header = f"Turns: {turns} | Bottleneck: {bn_lbl} ({round(bn_w * 100 / total_w)}%) | Σ {total_w} / CPU {sum(v[1] for v in agg.values())} ms"
        self.state.update_frame("profiling_total", self._render_block(header, agg, extra), mode="replace")

    async def monitor_loop(self):
        await self.sys_monitor.loop()
