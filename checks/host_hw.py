import platform
import shutil
import subprocess

def check_cpu_and_vulkan() -> list[dict]:
    results = []
    arch = platform.machine().lower()
    flags: set[str] = set()
    try:
        with open("/proc/cpuinfo", "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if line.startswith(("flags", "Features")):
                    flags.update(line.split(":", 1)[1].strip().lower().split())
                    break
    except Exception:
        pass

    if arch in ("x86_64", "amd64"):
        has_avx2 = "avx2" in flags
        has_avx512 = any(f.startswith("avx512") for f in flags)
        ok = "avx" in flags or has_avx2
        detail = f"arch={arch}, AVX={'yes' if 'avx' in flags else 'no'}, AVX2={'yes' if has_avx2 else 'no'}, AVX512={'yes' if has_avx512 else 'no'}"
    else:
        has_neon = "asimd" in flags or "neon" in flags
        ok = has_neon
        detail = f"arch={arch}, NEON/ASIMD={'yes' if has_neon else 'no'}"
    results.append({"name": "CPU SIMD instructions", "ok": ok, "detail": detail})

    vk_bin = shutil.which("vulkaninfo")
    if vk_bin:
        try:
            proc = subprocess.run([vk_bin, "--summary"], capture_output=True, text=True, timeout=4)
            lines = [ln.strip() for ln in proc.stdout.splitlines() if "deviceName" in ln]
            if lines:
                results.append({"name": "Vulkan GPU", "ok": True, "detail": "; ".join(lines)})
            else:
                results.append({"name": "Vulkan GPU", "ok": False, "detail": "No GPU devices reported by vulkaninfo"})
        except Exception as e:
            results.append({"name": "Vulkan GPU", "ok": False, "detail": f"vulkaninfo error: {e}"})
    else:
        results.append({"name": "Vulkan GPU", "ok": False, "detail": "vulkaninfo not installed (install vulkan-tools)"})

    return results
