import asyncio
import os
import shutil
from core.state import CoreState

class SystemResourceMonitor:
    def __init__(self, state: CoreState):
        self.state = state

    def collect(self) -> dict:
        mcfg = self.state.cfg.get("monitoring", {})
        if not mcfg.get("enabled", True):
            return {"enabled": False, "summary": "Resource monitoring disabled"}
        try:
            import psutil
            cpu_pct = psutil.cpu_percent(interval=None)
            vm = psutil.virtual_memory()
            ram_used_gb = round((vm.total - vm.available) / (1024**3), 1)
            ram_tot_gb = round(vm.total / (1024**3), 1)
            ram_pct = vm.percent
        except ImportError:
            load1 = os.getloadavg()[0] if hasattr(os, "getloadavg") else 0.0
            cpu_pct = round(min(100.0, load1 * 100 / max(1, os.cpu_count() or 1)), 1)
            ram_used_gb, ram_tot_gb, ram_pct = self._read_proc_mem()

        disks = []
        for mp in mcfg.get("mount_points", ["/"]):
            if os.path.exists(mp):
                du = shutil.disk_usage(mp)
                pct = round((du.used / max(1, du.total)) * 100)
                disks.append(f"{mp}: {pct}% (free {round(du.free / (1024**3), 1)}/{round(du.total / (1024**3), 1)} GB)")
            else:
                disks.append(f"{mp}: n/a")
        return {
            "enabled": True,
            "summary": f"CPU: {cpu_pct}% | RAM: {ram_used_gb}/{ram_tot_gb} GB ({ram_pct}%) | {' | '.join(disks)}",
        }

    def _read_proc_mem(self) -> tuple[float, float, float]:
        info = {}
        try:
            with open("/proc/meminfo", "r", encoding="utf-8") as f:
                for line in f:
                    parts = line.split()
                    if len(parts) >= 2:
                        info[parts[0].rstrip(":")] = int(parts[1])
            tot = info.get("MemTotal", 1)
            used = tot - info.get("MemAvailable", tot)
            return round(used / (1024**2), 1), round(tot / (1024**2), 1), round(used * 100 / tot, 1)
        except Exception:
            return 0.0, 0.0, 0.0

    async def loop(self):
        while True:
            mcfg = self.state.cfg.get("monitoring", {})
            self.state.update_stage("sys_resources", **self.collect())
            await asyncio.sleep(max(0.5, float(mcfg.get("interval_sec", 2.0))))
