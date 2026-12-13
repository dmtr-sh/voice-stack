import argparse
import os
from tui.app import VoiceTUI

if __name__ == "__main__":
    default_port = os.getenv("VA_PORT", "8003")
    p = argparse.ArgumentParser()
    p.add_argument("--url", default=f"http://127.0.0.1:{default_port}")
    VoiceTUI(p.parse_args().url).run()
