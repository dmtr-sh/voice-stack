import base64
import json
import threading
import websockets
from engines import detect_text_lang

async def run_lfm_omni_stream(
    audio_pcm: bytes,
    cfg: dict,
    audio_buffer: bytearray,
    buffer_lock: threading.Lock,
    set_playback,
    stop_event: threading.Event,
    abort_mgr=None,
) -> tuple[str, str]:
    rate = cfg["audio"]["api_rate"]
    asr_cfg = cfg["asr_tts"]
    sys_prompt = asr_cfg["prompts"].get("lfm_omni", "Answer concisely.")
    reply_text: list[str] = []

    try:
        async with websockets.connect(asr_cfg["lfm_uri"]) as ws:
            if abort_mgr:
                abort_mgr.register_ws(ws)
            try:
                await ws.send(json.dumps({
                    "type": "session.update",
                    "session": {
                        "instructions": sys_prompt,
                        "modalities": ["text", "audio"],
                        "input_audio_format": "pcm16",
                        "input_audio_sample_rate": rate,
                        "temperature": 0.2,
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
                        with buffer_lock:
                            audio_buffer.clear()
                        break
                    event = json.loads(message)
                    etype = event.get("type", "")
                    if etype in ("response.text.delta", "response.output_text.delta"):
                        reply_text.append(event.get("delta", ""))
                    elif etype in ("response.audio.delta", "response.output_audio.delta"):
                        raw_pcm = base64.b64decode(event["delta"])
                        with buffer_lock:
                            audio_buffer.extend(raw_pcm)
                    elif etype in ("response.done", "error"):
                        if not stop_event.is_set():
                            set_playback(True)
                        break
            finally:
                if abort_mgr:
                    abort_mgr.unregister_ws(ws)
    except Exception:
        if stop_event.is_set():
            with buffer_lock:
                audio_buffer.clear()
            return "", "ru"
        raise

    if stop_event.is_set():
        return "", "ru"
    answer = "".join(reply_text).strip()
    cfg_lang = cfg["active"].get("lang", "auto")
    det_lang = detect_text_lang(answer) if cfg_lang == "auto" else cfg_lang
    return answer, det_lang

