import json
import sys
from checks.config_check import check_providers_config
from checks.host_audio import check_audio_devices
from checks.host_hw import check_cpu_and_vulkan
from checks.provider_check import benchmark_provider_model, check_provider_api
from checks.rest_check import check_rest_api

def run_checks(args, base_url: str):
    target = args.target
    items: list[dict] = []

    if target in ("all", "host"):
        items.extend(check_cpu_and_vulkan())
        items.extend(check_audio_devices())
    if target in ("all", "config"):
        items.extend(check_providers_config(args.config))
    if target in ("all", "api"):
        items.extend(check_rest_api(base_url))
    if target == "provider":
        if not args.provider_url:
            sys.exit("Specify --provider-url (e.g. http://127.0.0)")
        items.extend(check_provider_api(args.provider_url, args.api_key))
        if args.model:
            items.extend(benchmark_provider_model(args.provider_url, args.model, args.api_key))

    passed = sum(1 for x in items if x["ok"])
    failed = len(items) - passed

    if args.format == "json":
        print(json.dumps({"ok": failed == 0, "passed": passed, "failed": failed, "checks": items}, ensure_ascii=False, indent=2))
    else:
        for x in items:
            mark = "\033[92m✔\033[0m" if x["ok"] else "\033[91m✘\033[0m"
            print(f" {mark} {x['name']}: {x['detail']}")
        print(f"\nSummary: {passed} passed, {failed} failed.")

    if failed > 0:
        sys.exit(1)
