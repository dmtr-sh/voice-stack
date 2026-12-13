import time
import httpx

def check_rest_api(base_url: str) -> list[dict]:
    base = base_url.rstrip("/")
    results = []
    with httpx.Client(timeout=6.0) as client:
        for path, label in (
            ("/api/v1/status", "GET /api/v1/status"),
            ("/api/v1/setting", "GET /api/v1/setting"),
            ("/api/v1/providers", "GET /api/v1/providers"),
            ("/api/v1/frames/messages", "GET /api/v1/frames/messages"),
        ):
            t0 = time.monotonic()
            try:
                r = client.get(f"{base}{path}")
                ms = round((time.monotonic() - t0) * 1000, 1)
                ok = r.status_code in (200, 403)
                results.append({"name": label, "ok": ok, "detail": f"HTTP {r.status_code} ({ms} ms)"})
            except Exception as e:
                results.append({"name": label, "ok": False, "detail": str(e)})

        try:
            r = client.post(f"{base}/api/v1/frames/check_probe", json={"text": "ok", "mode": "replace"})
            ok = r.status_code == 200 and r.json().get("content") == "ok"
            results.append({"name": "POST /api/v1/frames/{tag}", "ok": ok, "detail": f"HTTP {r.status_code}"})
        except Exception as e:
            results.append({"name": "POST /api/v1/frames/{tag}", "ok": False, "detail": str(e)})

    return results
