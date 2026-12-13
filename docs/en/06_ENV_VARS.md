# 06. Environment Variables (`VA_*`)

Environment variables take highest precedence and override values loaded from `configs/*.json`.

## Server & Federation

| Variable | Default | Description |
| :--- | :--- | :--- |
| `VA_HOST` | `0.0.0.0` | FastAPI bind host |
| `VA_PORT` | `8003` | API, Web UI, and CLI port |
| `VA_SHARE_PROVIDERS` | `true` | Enable `GET /api/v1/providers` catalog sharing |
| `VA_PEERS` | — | Comma-separated peer URLs to sync on startup |

## Models & Providers

| Variable | Default | Description |
| :--- | :--- | :--- |
| `VA_ASR_PROVIDER` | `lfm3_omni` | Active ASR provider ID |
| `VA_ASR_MODEL` | `lfm3` | ASR engine (`lfm3` or `whisper`) |
| `VA_WHISPER_MODEL` | `small` | Local Whisper model size (`tiny`, `base`, `small`, `medium`) |
| `VA_WHISPER_DIR` | `./models/whisper` | Whisper model cache directory |
| `VA_BRAIN_ID` | `lfm3_omni` | Active LLM provider ID |
| `VA_LLM_MODEL` | `lfm3-omni` | Active LLM model ID |
| `VA_LLM_URL` | — | Override `base_url` of the active LLM provider |
| `VA_LLM_API_KEY` | `none` | API key for the active LLM provider |
| `VA_TTS_PROVIDER` | `lfm3_omni` | Active TTS provider ID |
| `VA_TTS_MODEL` | `lfm3` | TTS engine (`lfm3` or `piper`) |
| `VA_PIPER_MODEL` | — | Path to Piper `.onnx` voice file |
| `VA_LFM_URI` | `ws://127.0.0.1:8082/v1/realtime` | WebSocket URI for LFM3-Omni |

## Pipeline & Audio

| Variable | Default | Description |
| :--- | :--- | :--- |
| `VA_LANG` | `auto` | Recognition and reply language (`auto`, `ru`, `en`) |
| `VA_TTS_LANG` | `auto` | Speech synthesis language (`auto`, `ru`, `en`) |
| `VA_SEARCH` | `false` | Enable web search before LLM inference (`true` / `false`) |
| `VA_OMNI` | `false` | Enable Speech-to-Speech passthrough mode (`true` / `false`) |
| `VA_INPUT_DEVICE` | `default` | Input audio device index or substring |
| `VA_OUTPUT_DEVICE` | `default` | Output audio device index or substring |
| `VA_ASR_16K` | `true` | Enable `16kHz` ASR preset and trailing silence trim |
| `VA_VOICE_THRESHOLD` | `220` | VAD amplitude threshold |
| `VA_SILENCE_SEC` | `1.2` | Trailing silence duration to end utterance (sec) |
| `VA_MIC_GAIN` | `2.5` | Software microphone gain multiplier |
