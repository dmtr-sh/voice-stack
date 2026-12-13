import asyncio
from core.audio_io import AudioIO
from core.control import PipelineController
from core.model_manager import ModelManager
from core.profiler import SystemProfiler
from core.replay import StageReplayer
from core.stage_abort import StageAbortManager
from core.stage_runners import StageRunner
from core.state import CoreState

class AssistantPipeline:
    def __init__(self, config_path: str = "configs/server.json"):
        self.state = CoreState(config_path)
        self.models = ModelManager(self.state)
        self.audio = AudioIO(self.state)
        self.profiler = SystemProfiler(self.state)
        self.abort_mgr = StageAbortManager(self)
        self.stages = StageRunner(self.state, self.models, self.audio, self.profiler, self.abort_mgr)
        self.ctrl = PipelineController(self)
        self.replayer = StageReplayer(self)
        self.external_queue: asyncio.Queue | None = None

    def execute_command(self, action: str, stage: str | None = None) -> dict:
        return self.ctrl.execute_command(action, stage)

    def update_settings(self, patch: dict) -> dict:
        return self.ctrl.update_settings(patch)

    async def handle_frame_input(self, tag: str, text: str, mode: str = "replace") -> dict:
        if tag in ("in_asr", "in_llm", "in_tts"):
            self.state.log_system(f"Stage input [{tag}]: {text[:60]}")
            if self.external_queue is not None:
                await self.external_queue.put({"target": tag, "text": text})
            return {"status": "queued", "target": tag, "text": text}
        content = self.state.update_frame(tag, text, mode)
        return {"status": "updated", "tag": tag, "mode": mode, "content": content}

    async def process_pipeline(self, audio_pcm: bytes | None = None, text_for_llm: str | None = None, text_for_tts: str | None = None):
        self.audio.is_busy_processing = True
        self.state.interrupt_event.clear()
        self.profiler.start_turn()
        act = self.state.cfg.get("active", {})
        is_omni = audio_pcm is not None and act.get("omni_passthrough", False) and act.get("asr") == "lfm3" and act.get("tts") == "lfm3"
        try:
            if is_omni:
                await self.stages.run_omni(audio_pcm)
                return
            if audio_pcm is not None:
                text_for_llm = await self.stages.run_asr(audio_pcm)
            if text_for_llm and not self.state.interrupt_event.is_set():
                text_for_tts = await self.stages.run_llm(text_for_llm)
            if text_for_tts and not self.state.interrupt_event.is_set():
                await self.stages.run_tts(text_for_tts)
        except Exception as e:
            if not self.state.interrupt_event.is_set():
                self.state.log_system(f"Pipeline error: {e}")
        finally:
            if not self.state.interrupt_event.is_set():
                self.profiler.finish_turn(act.get("lang", "auto"), self.state.detected_lang, {"asr": act.get("asr", "-"), "llm": act.get("llm", "-"), "tts": act.get("tts", "-")}, is_omni=is_omni)
            self.audio.is_busy_processing = False
            self.state.current_stage = "idle"

    async def _external_worker(self):
        while True:
            item = await self.external_queue.get()
            if self.state.paused:
                continue
            target = item["target"]
            if target == "replay_audio":
                await self.process_pipeline(audio_pcm=item["pcm"])
            elif target == "in_asr":
                text = item["text"]
                self.state.last_inputs["asr_raw"] = text
                self.state.update_frame("asr_raw", text, mode="replace")
                cleaned = self.models.postprocess_asr(text)
                self.state.last_inputs["asr_text"] = cleaned
                self.state.update_frame("asr_text", cleaned, mode="replace")
                await self.process_pipeline(text_for_llm=cleaned)
            elif target == "in_llm":
                text = item["text"]
                self.state.last_inputs["asr_text"] = text
                self.state.update_frame("asr_text", text, mode="replace")
                await self.process_pipeline(text_for_llm=text)
            elif target == "in_tts":
                await self.process_pipeline(text_for_tts=item["text"])

            act = self.state.cfg["active"]
            if act.get("input_mode", "voice") != "voice" and act.get("auto_return_voice", False) and target != "replay_audio":
                self.update_settings({"active": {"input_mode": "voice"}})

    async def run_forever(self):
        self.state.loop = asyncio.get_running_loop()
        self.external_queue = asyncio.Queue()
        asyncio.create_task(self._external_worker())
        asyncio.create_task(self.profiler.monitor_loop())
        await self.audio.listen_loop(lambda pcm: self.process_pipeline(audio_pcm=pcm))
