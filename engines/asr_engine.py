import base64
import json
import threading
import numpy as np
import websockets
from engines.text_utils import detect_text_lang

def transcribe_whisper(audio_pcm: bytes, model, lang: str | None) -> tuple[str, str]:
    audio_f32 = np.frombuffer(audio_pcm, dtype=np.int16).astype(np.float32) / 32768.0
    whisper_lang = None if lang in (None, "auto") else lang
    segments, info = model.transcribe(
        audio_f32, beam_size=1, language=whisper_lang, vad_filter=True
    )
    text = " ".join(seg.text.strip() for seg in segments).strip()
    detected = getattr(info, "language", None) or detect_text_lang(text)
    return text, detected

async def transcribe_lfm(audio_pcm: bytes, cfg: dict, stop_event: threading.Event, abort_mgr=None) -> tuple[str, str]:
    rate = cfg["audio"]["api_rate"]
    asr_cfg = cfg["asr_tts"]
    transcript: list[str] = []
    try:
        async with websockets.connect(asr_cfg["lfm_uri"]) as ws:
            if abort_mgr:
                abort_mgr.register_ws(ws)
            try:
                await ws.send(json.dumps({
                    "type": "session.update",
                    "session": {
                        "instructions": asr_cfg["prompts"]["lfm_asr"],
                        "modalities": ["text"],
                        "input_audio_format": "pcm16",
                        "input_audio_sample_rate": rate,
                        "max_response_output_tokens": 120,
                        "temperature": 0.0,
                    },
                }))

                for i in range(0, len(audio_pcm), 16384):
                    if stop_event.is_set():
                        return "", "ru"
                    b64 = base64.b64encode(audio_pcm[i : i + 16384]).decode("ascii")
                    await ws.send(json.dumps({"type": "input_audio_buffer.append", "audio": b64}))

                await ws.send(json.dumps({"type": "input_audio_buffer.commit"}))
                await ws.send(json.dumps({"type": "response.create"}))

                async for message in ws:
                    if stop_event.is_set():
                        break
                    event = json.loads(message)
                    etype = event.get("type", "")
                    if etype in ("response.text.delta", "response.output_text.delta"):
                        transcript.append(event.get("delta", ""))
                    elif etype in ("response.done", "error"):
                        break
            finally:
                if abort_mgr:
                    abort_mgr.unregister_ws(ws)
    except Exception:
        if stop_event.is_set():
            return "", "ru"
        raise

    if stop_event.is_set():
        return "", "ru"
    text = "".join(transcript).strip()
    cfg_lang = cfg["active"].get("lang", "auto")
    detected = detect_text_lang(text) if cfg_lang == "auto" else cfg_lang
    return text, detected
