import argparse
import httpx
import json
import os
import sys
from checks.runner import run_checks

def _cast_val(raw: str):
    low = raw.lower()
    if low in ("true", "false"):
        return low == "true"
    try:
        return int(raw)
    except ValueError:
        pass
    try:
        return float(raw)
    except ValueError:
        return raw

def main():
    default_port = os.getenv("VA_PORT", "8003")
    p = argparse.ArgumentParser(description="Voice Assistant CLI control & diagnostics")
    p.add_argument("--url", default=f"http://127.0.0.1:{default_port}", help="Base server URL")
    sub = p.add_subparsers(dest="command", required=True)

    p_cmd = sub.add_parser("cmd", help="Pipeline control command (interrupt, pause, resume)")
    p_cmd.add_argument("action", choices=["interrupt", "pause", "resume"])
    p_cmd.add_argument("--stage", default=None)

    p_send = sub.add_parser("send", help="Send text to a frame or stage input (in_asr, in_llm, in_tts)")
    p_send.add_argument("tag", help="Target tag (in_asr, in_llm, in_tts, messages)")
    p_send.add_argument("text", help="Text payload")
    p_send.add_argument("--mode", choices=["replace", "append"], default="replace")

    p_set = sub.add_parser("set", help="Update settings (key=val or section.key=val)")
    p_set.add_argument("pairs", nargs="+", help="Pairs like llm=qwen search=false share_providers=true")

    p_rep = sub.add_parser("replay", help="Replay a pipeline stage (asr, dict, llm, tts, omni)")
    p_rep.add_argument("stage", choices=["asr", "audio", "omni", "dict", "llm", "tts"])

    p_abt = sub.add_parser("abort", help="Abort an active stage request (asr, llm, tts, all)")
    p_abt.add_argument("stage", choices=["asr", "llm", "tts", "all"], default="all", nargs="?")

    p_disc = sub.add_parser("discover", help="Discover models from OpenAI-compatible endpoint")
    p_disc.add_argument("--brain", default=None)

    sub.add_parser("providers", help="Export local provider catalog")

    p_sync = sub.add_parser("sync-providers", help="Sync providers from configured peers or given URL")
    p_sync.add_argument("peer_url", nargs="?", default=None, help="Optional peer URL")
    p_sync.add_argument("--save", action="store_true", help="Persist result to configs/providers.json")

    sub.add_parser("save-providers", help="Persist in-memory providers to configs/providers.json")
    sub.add_parser("reset-profiler", help="Reset profiling statistics")
    sub.add_parser("status", help="Show current server status and settings")

    p_chk = sub.add_parser("check", help="Run host, config, provider, and REST API diagnostics")
    p_chk.add_argument("target", choices=["all", "host", "config", "provider", "api"], default="all", nargs="?")
    p_chk.add_argument("--provider-url", default="", help="Provider base URL (e.g. http://127.0.0)")
    p_chk.add_argument("--api-key", default="none", help="Provider API key")
    p_chk.add_argument("--model", default="", help="Model ID for latency benchmark")
    p_chk.add_argument("--config", default="configs/providers.json", help="Path to providers.json")
    p_chk.add_argument("--format", choices=["text", "json"], default="text", help="Output format")

    args = p.parse_args()
    base = args.url.rstrip("/")

    if args.command == "check":
        run_checks(args, base)
        return

    with httpx.Client(timeout=15.0) as client:
        if args.command == "cmd":
            r = client.post(f"{base}/api/v1/command", json={"action": args.action, "stage": args.stage})
        elif args.command == "send":
            r = client.post(f"{base}/api/v1/frames/{args.tag}", json={"text": args.text, "mode": args.mode})
        elif args.command == "set":
            patch: dict = {}
            for pair in args.pairs:
                if "=" not in pair:
                    sys.exit(f"Invalid format: {pair} (expected key=value)")
                k, v = pair.split("=", 1)
                sec, key = k.split(".", 1) if "." in k else ("active", k)
                patch.setdefault(sec, {})[key] = _cast_val(v)
            r = client.patch(f"{base}/api/v1/setting", json=patch)
        elif args.command == "replay":
            r = client.post(f"{base}/api/v1/replay/{args.stage}")
        elif args.command == "abort":
            r = client.post(f"{base}/api/v1/abort/{args.stage}")
        elif args.command == "discover":
            q = f"?brain_id={args.brain}" if args.brain else ""
            r = client.post(f"{base}/api/v1/brains/discover{q}")
        elif args.command == "providers":
            r = client.get(f"{base}/api/v1/providers")
        elif args.command == "sync-providers":
            payload = {"peer_url": args.peer_url, "persist": True if args.save else None}
            r = client.post(f"{base}/api/v1/providers/sync", json=payload)
        elif args.command == "save-providers":
            r = client.post(f"{base}/api/v1/providers/save")
        elif args.command == "reset-profiler":
            r = client.post(f"{base}/api/v1/profiler/reset")
        elif args.command == "status":
            r = client.get(f"{base}/api/v1/status")

        r.raise_for_status()
        print(json.dumps(r.json(), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
