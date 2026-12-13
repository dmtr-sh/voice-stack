import asyncio
from typing import Any

class StageAbortManager:
    """Safely abort an active stage (ASR, LLM, TTS, Omni) and close its transport."""

    def __init__(self, pipeline):
        self.pipe = pipeline
        self._active_ws: Any = None
        self._active_session: Any = None

    def register_ws(self, ws: Any):
        self._active_ws = ws

    def unregister_ws(self, ws: Any = None):
        if ws is None or self._active_ws is ws:
            self._active_ws = None

    def register_session(self, session: Any):
        self._active_session = session

    def unregister_session(self, session: Any = None):
        if session is None or self._active_session is session:
            self._active_session = None

    async def abort_stage(self, stage: str = "all") -> dict:
        stage = stage.lower()
        st = self.pipe.state
        st.interrupt_event.set()
        self.pipe.audio.clear_playback()

        if self.pipe.external_queue is not None:
            while not self.pipe.external_queue.empty():
                try:
                    self.pipe.external_queue.get_nowait()
                except Exception:
                    break

        closed_transport = []
        ws = self._active_ws
        if ws is not None:
            self._active_ws = None
            try:
                await asyncio.wait_for(ws.close(), timeout=1.0)
                closed_transport.append("ws")
            except Exception:
                pass

        sess = self._active_session
        if sess is not None:
            self._active_session = None
            try:
                sess.close()
                closed_transport.append("http")
            except Exception:
                pass

        targets = ("asr_status", "llm_status", "tts_status") if stage == "all" else (f"{stage}_status",)
        for key in targets:
            if key in st.telemetry:
                st.update_stage(key, state="aborted")

        st.current_stage = "idle"
        mode = st.cfg["active"].get("input_mode", "voice")
        if not st.paused:
            st.update_stage(
                "audio_in",
                state="listening" if mode == "voice" else f"text:{mode}",
                level=0,
                approved=False,
            )

        info = f" ({', '.join(closed_transport)})" if closed_transport else ""
        st.log_system(f"Aborted stage [{stage.upper()}]{info}")
        return {"status": "aborted", "stage": stage, "closed": closed_transport}
