import asyncio
import time
from engines.omni_engine import run_lfm_omni_stream
from engines import ask_qwen, detect_text_lang, speak_lfm, speak_piper, transcribe_lfm, transcribe_whisper, web_search

class StageRunner:
    def __init__(self, state, models, audio, profiler, abort_mgr=None):
        self.state = state
        self.models = models
        self.audio = audio
        self.profiler = profiler
        self.abort_mgr = abort_mgr

    async def run_asr(self, audio_pcm: bytes) -> str:
        self.state.last_inputs["audio_pcm"] = audio_pcm
        self.state.current_stage = "asr"
        engine = self.state.cfg["active"]["asr"]
        cfg_lang = self.state.cfg["active"].get("lang", "auto")
        audio_sec = max(0.01, len(audio_pcm) / (2 * self.state.cfg["audio"]["api_rate"]))
        self.state.update_stage("asr_status", state="running", model=f"{engine} ({cfg_lang})")
        t0, c0 = time.monotonic(), time.process_time()

        if engine == "whisper":
            model = await asyncio.to_thread(self.models.get_whisper)
            raw_text, det_lang = await asyncio.to_thread(transcribe_whisper, audio_pcm, model, cfg_lang)
        else:
            raw_text, det_lang = await transcribe_lfm(audio_pcm, self.state.cfg, self.state.interrupt_event, self.abort_mgr)

        if self.state.interrupt_event.is_set():
            return ""
        self.state.detected_lang = det_lang if cfg_lang == "auto" else cfg_lang
        elapsed_ms = int((time.monotonic() - t0) * 1000)
        self.profiler.record_stage("asr", elapsed_ms, int((time.process_time() - c0) * 1000))
        self.state.update_stage("asr_status", state="done", model=f"{engine} [{self.state.detected_lang}]", elapsed_ms=elapsed_ms, speed=f"{audio_sec / max(0.001, elapsed_ms / 1000.0):.1f}x RT")

        self.state.last_inputs["asr_raw"] = raw_text
        self.state.update_frame("asr_raw", raw_text, mode="replace")
        final_text = self.models.postprocess_asr(raw_text)
        self.state.last_inputs["asr_text"] = final_text
        self.state.update_frame("asr_text", final_text, mode="replace")
        return final_text

    async def run_llm(self, user_text: str) -> str:
        self.state.last_inputs["asr_text"] = user_text
        self.state.current_stage = "llm"
        llm_model = self.state.cfg["active"].get("llm", "qwen")
        cfg_lang = self.state.cfg["active"].get("lang", "auto")
        eff_lang = detect_text_lang(user_text, self.state.detected_lang) if cfg_lang == "auto" else cfg_lang

        search_ctx = ""
        if self.state.cfg["active"].get("search", True):
            scfg = self.state.cfg["search"]
            region = "ru-ru" if eff_lang == "ru" else "wt-wt"
            ts0, cs0 = time.monotonic(), time.process_time()
            search_ctx = await asyncio.to_thread(web_search, user_text, scfg["max_results"], region)
            self.profiler.record_stage("search", int((time.monotonic() - ts0) * 1000), int((time.process_time() - cs0) * 1000), meta="OK" if search_ctx else "EMPTY")
        else:
            self.profiler.record_stage("search", 0, 0, meta="OFF")

        if self.state.interrupt_event.is_set():
            return ""
        self.state.update_stage("llm_status", state="running", model=f"{llm_model} [{eff_lang}]")
        self.state.update_frame("messages", f"User ({eff_lang}): {user_text}\n", mode="append")
        t0, c0 = time.monotonic(), time.process_time()

        answer = await asyncio.to_thread(
            ask_qwen, user_text, self.state.history, self.state.cfg, eff_lang, search_ctx, self.state.interrupt_event, self.abort_mgr
        )
        if self.state.interrupt_event.is_set() or not answer:
            return ""

        elapsed_ms = int((time.monotonic() - t0) * 1000)
        self.profiler.record_stage("llm", elapsed_ms, int((time.process_time() - c0) * 1000))
        self.state.update_stage("llm_status", state="done", model=f"{llm_model} [{eff_lang}]", elapsed_ms=elapsed_ms, speed=f"{max(1, len(answer) // 4) / max(0.001, elapsed_ms / 1000.0):.1f} tok/s")

        self.state.last_inputs["llm_text"] = answer
        self.state.history.extend([{"role": "user", "content": user_text}, {"role": "assistant", "content": answer}])
        self.state.turns_count += 1
        self.state.update_frame("messages", f"Assistant: {answer}\n\n", mode="append")
        self.state.update_stage("session_metrics", uptime_sec=int(time.monotonic() - self.state.start_time), turns=self.state.turns_count, in_dev=str(self.state.cfg["audio"].get("input_device") or "default"), out_dev=str(self.state.cfg["audio"].get("output_device") or "default"))
        return answer

    async def run_tts(self, text: str):
        if not text or self.state.interrupt_event.is_set():
            return
        self.state.last_inputs["llm_text"] = text
        self.state.current_stage = "tts"
        engine = self.state.cfg["active"]["tts"]
        self.state.update_stage("tts_status", state="running", model=engine)
        t0, c0 = time.monotonic(), time.process_time()

        if engine == "piper":
            voice = await asyncio.to_thread(self.models.get_piper)
            await asyncio.to_thread(speak_piper, text, voice, self.audio.audio_buffer, self.audio.buffer_lock, self.audio.set_playback, self.state.interrupt_event)
        else:
            await speak_lfm(text, self.state.cfg, self.audio.audio_buffer, self.audio.buffer_lock, self.audio.set_playback, self.state.interrupt_event, self.abort_mgr)

        if self.state.interrupt_event.is_set():
            return
        elapsed_ms = int((time.monotonic() - t0) * 1000)
        self.profiler.record_stage("tts", elapsed_ms, int((time.process_time() - c0) * 1000))
        self.state.update_stage("tts_status", state="done", elapsed_ms=elapsed_ms, speed=f"{len(text) / max(0.001, elapsed_ms / 1000.0):.1f} ch/s")

    async def run_omni(self, audio_pcm: bytes):
        self.state.last_inputs["audio_pcm"] = audio_pcm
        self.state.current_stage = "omni"
        self.state.update_stage("asr_status", state="running", model="lfm3-omni (S2S)")
        self.state.update_stage("llm_status", state="skipped", model="omni-passthrough")
        self.state.update_stage("tts_status", state="streaming", model="lfm3-omni (S2S)")
        t0, c0 = time.monotonic(), time.process_time()

        answer, det_lang = await run_lfm_omni_stream(
            audio_pcm, self.state.cfg, self.audio.audio_buffer, self.audio.buffer_lock, self.audio.set_playback, self.state.interrupt_event, self.abort_mgr
        )
        if self.state.interrupt_event.is_set() or not answer:
            return

        elapsed_ms = int((time.monotonic() - t0) * 1000)
        self.state.detected_lang = det_lang
        self.profiler.record_stage("asr", elapsed_ms, int((time.process_time() - c0) * 1000))
        self.state.update_stage("asr_status", state="done", model=f"omni [{det_lang}]", elapsed_ms=elapsed_ms)
        self.state.update_stage("tts_status", state="done", elapsed_ms=elapsed_ms)

        self.state.last_inputs["llm_text"] = answer
        self.state.update_frame("asr_raw", "[Omni Voice Input]", mode="replace")
        self.state.update_frame("asr_text", "[Omni S2S Audio Reply]", mode="replace")
        self.state.history.extend([{"role": "user", "content": "[audio]"}, {"role": "assistant", "content": answer}])
        self.state.turns_count += 1
        self.state.update_frame("messages", f"User (audio): ...\nAssistant (Omni): {answer}\n\n", mode="append")
