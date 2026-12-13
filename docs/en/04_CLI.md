# 04. CLI & Diagnostics Guide (`cli.py`)

Default server URL: `http://127.0.0.1:8003` (override via `--url` or `VA_PORT`).

## Pipeline Control & Replay
```bash
python cli.py status
python cli.py cmd interrupt
python cli.py cmd pause
python cli.py cmd resume

python cli.py send in_llm "Hello, what is the weather today?"
python cli.py replay asr
python cli.py replay dict
python cli.py replay llm
python cli.py replay tts
```

## Settings & Peer Sync
```bash
python cli.py set llm=qwen search=false omni_passthrough=true
python cli.py set audio.asr_preset_16k=true
python cli.py discover --brain local_llamacpp
python cli.py providers
python cli.py sync-providers
python cli.py sync-providers http://192.168.1.42:8003 --save
python cli.py save-providers
```

## Diagnostics (`check`)
```bash
python cli.py check host
python cli.py check config
python cli.py check api --format json
python cli.py check provider --provider-url http://127.0.0 --model qwen
python cli.py check all
```
