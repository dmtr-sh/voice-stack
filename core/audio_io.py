import asyncio
from collections import deque
import threading
import time
import numpy as np
import sounddevice as sd
from core.audio_dsp import downsample_to_pcm16, select_capture_rates, trim_trailing_silence
from core.state import CoreState

class AudioIO:
    def __init__(self, state: CoreState):
        self.state = state
        self.audio_buffer = bytearray()
        self.buffer_lock = threading.Lock()
        self.playback_allowed = False
        self.is_playing = False
        self.is_busy_processing = False
        self.mic_queue: asyncio.Queue | None = None

    def set_playback(self, val: bool):
        with self.buffer_lock:
            self.playback_allowed = val

    def clear_playback(self):
        with self.buffer_lock:
            self.audio_buffer.clear()
            self.playback_allowed = False
            self.is_playing = False

    def is_busy(self) -> bool:
        return self.is_busy_processing or self.is_playing or len(self.audio_buffer) > 0

    def is_voice_enabled(self) -> bool:
        return self.state.cfg.get("active", {}).get("input_mode", "voice") == "voice"

    def resolve_device(self, dev_spec, kind: str):
        if dev_spec is None or dev_spec == "":
            return None
        if isinstance(dev_spec, int):
            return dev_spec
        if isinstance(dev_spec, str):
            if dev_spec.isdigit():
                return int(dev_spec)
            for idx, d in enumerate(sd.query_devices()):
                max_ch = d["max_input_channels"] if kind == "input" else d["max_output_channels"]
                if max_ch > 0 and dev_spec.lower() in d["name"].lower():
                    return idx
        return None

    async def listen_loop(self, on_speech_ready):
        self.mic_queue = asyncio.Queue()
        while True:
            acfg = self.state.cfg["audio"]
            preset_16k = bool(acfg.get("asr_preset_16k", True))
            in_dev = self.resolve_device(acfg.get("input_device"), "input")
            out_dev = self.resolve_device(acfg.get("output_device"), "output")

            try:
                native_rate, target_rate = select_capture_rates(in_dev, acfg)
            except Exception:
                native_rate, target_rate = 48000, 16000
            acfg["api_rate"] = target_rate

            out_rate = 22050 if self.state.cfg["active"]["tts"] == "piper" else 24000
            try:
                sd.check_output_settings(device=out_dev, samplerate=out_rate, channels=1, dtype="int16")
            except Exception:
                od = sd.query_devices(out_dev, kind="output") if out_dev is not None else sd.query_devices(kind="output")
                out_rate = int(od.get("default_samplerate", 48000))

            def mic_callback(indata, frames, time_info, status):
                if self.state.paused or self.is_busy() or not self.is_voice_enabled():
                    return
                pcm16 = downsample_to_pcm16(indata[:, 0], native_rate, target_rate, self.state.cfg["audio"]["mic_gain"])
                if self.state.loop and self.mic_queue:
                    self.state.loop.call_soon_threadsafe(self.mic_queue.put_nowait, pcm16)

            def speaker_callback(outdata, frames, time_info, status):
                with self.buffer_lock:
                    if not self.playback_allowed or len(self.audio_buffer) == 0:
                        outdata.fill(0)
                        if len(self.audio_buffer) == 0:
                            self.is_playing = False
                            self.playback_allowed = False
                        return
                    self.is_playing = True
                    take = min(frames * 2, len(self.audio_buffer))
                    take -= take % 2
                    chunk = bytes(self.audio_buffer[:take])
                    del self.audio_buffer[:take]
                samples = np.frombuffer(chunk, dtype=np.int16)
                outdata[: len(samples), 0] = samples
                outdata[len(samples) :, 0] = 0

            with (
                sd.InputStream(device=in_dev, samplerate=native_rate, blocksize=int(native_rate * 0.1), dtype="float32", channels=1, callback=mic_callback),
                sd.OutputStream(device=out_dev, samplerate=out_rate, blocksize=2048, dtype="int16", channels=1, callback=speaker_callback),
            ):
                self.state.log_system(f"Audio: capture {native_rate} Hz -> ASR {target_rate} Hz (16k preset={'on' if preset_16k else 'off'}).")
                speaking = False
                speech_start = last_voice = last_meter = 0.0
                preroll = deque(maxlen=acfg["preroll_chunks"])
                chunks: list[np.ndarray] = []

                while True:
                    if bool(self.state.cfg["audio"].get("asr_preset_16k", True)) != preset_16k:
                        break
                    try:
                        pcm16 = await asyncio.wait_for(self.mic_queue.get(), timeout=0.3)
                    except asyncio.TimeoutError:
                        continue

                    if self.state.paused or self.is_busy() or not self.is_voice_enabled():
                        speaking = False
                        preroll.clear()
                        chunks.clear()
                        continue

                    amp = int(np.abs(pcm16).mean())
                    now = time.monotonic()
                    thresh = self.state.cfg["audio"]["voice_threshold"]

                    if not speaking:
                        preroll.append(pcm16)
                        if amp > thresh:
                            speaking = True
                            speech_start = last_voice = now
                            chunks = list(preroll)
                            preroll.clear()
                    else:
                        if amp > thresh:
                            last_voice = now
                        chunks.append(pcm16)

                    if now - last_meter > 0.1:
                        last_meter = now
                        cur_bytes = sum(c.nbytes for c in chunks)
                        approved = speaking and ((last_voice - speech_start) >= self.state.cfg["audio"]["min_speech_sec"])
                        self.state.telemetry["audio_in"].update({
                            "state": "recording" if speaking else "listening",
                            "level": amp, "threshold": thresh, "approved": approved, "chunk_bytes": cur_bytes, "rate": target_rate,
                        })
                        self.state.emit("telemetry", {"audio_in": self.state.telemetry["audio_in"]})

                    sil_sec = self.state.cfg["audio"]["silence_sec"]
                    if speaking and (now - last_voice > sil_sec):
                        speaking = False
                        if (last_voice - speech_start) < self.state.cfg["audio"]["min_speech_sec"]:
                            chunks.clear()
                            continue
                        raw_audio = b"".join(c.tobytes() for c in chunks)
                        chunks.clear()
                        if preset_16k:
                            raw_audio = trim_trailing_silence(raw_audio, target_rate, sil_sec, acfg.get("tail_keep_sec", 0.25))
                        await on_speech_ready(raw_audio)
