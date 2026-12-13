# 00. Overview & Architecture

## Pipeline Modes
1. **3-Stage (`ASR -> LLM -> TTS`)**:
   * **ASR**: local `faster-whisper` or `LFM3-Realtime` WebSocket.
   * **Dictionary**: regex and exact-word post-processing (`configs/dictionary.json`).
   * **LLM**: any OpenAI-compatible endpoint (`llama.cpp`, LM Studio, vLLM) + optional `ddgs` web search.
   * **TTS**: local `Piper` (ONNX) or `LFM3-Realtime`.
2. **Omni S2S (`omni_passthrough: true`)**: end-to-end Speech-to-Speech streaming via `LFM3-Omni`.

## Core Capabilities
* **Input Source Switching**: capture from microphone (`voice`) or submit text directly to `asr_raw` or `asr_text` frames.
* **Stage Replay & Abort**: replay (`↻`) any stage from cached inputs or abort (`✕`) stalled requests by cleanly closing the active WebSocket/HTTP transport.
* **ASR Input Optimization**: `16kHz` preset selects optimal hardware capture rates (`16/32/48 kHz`) and trims trailing silence.
* **Peer Federation**: share and import provider catalogs across nodes with hop counting (`max_hops`), endpoint rewriting, health probing, and average latency metrics (`quality`).
