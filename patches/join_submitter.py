#!/usr/bin/env python3
"""Rebuild src/modules/submitter.ts from patches/ts/b64_*.txt (full OTP+CSRF version)."""
from pathlib import Path
import base64, sys, urllib.request

ROOT = Path(__file__).resolve().parents[1]
PARTS_DIR = Path(__file__).resolve().parent / "ts"
TARGET = ROOT / "src" / "modules" / "submitter.ts"
N = 10
RAW_BASE = "https://raw.githubusercontent.com/Simple-ProgrammerXs/rbx-enforcement-ban-tool-web/main/patches/ts"

def main():
    chunks = []
    for i in range(1, N + 1):
        local = PARTS_DIR / f"b64_{i:02d}.txt"
        if local.exists():
            chunks.append(local.read_text().strip())
            print(f"local {local.name}")
            continue
        url = f"{RAW_BASE}/b64_{i:02d}.txt"
        print(f"fetch {url}")
        with urllib.request.urlopen(url, timeout=30) as r:
            chunks.append(r.read().decode().strip())
    data = base64.b64decode("".join(chunks))
    if b"obtainAndValidateOtpSession" not in data or b"Refreshing XSRF token" not in data:
        print("ERROR: decoded file missing OTP/CSRF markers", file=sys.stderr)
        sys.exit(1)
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_bytes(data)
    print(f"OK wrote {TARGET} ({len(data)} bytes)")
    print("Next: bun run build && DASHBOARD_HOST=0.0.0.0 bun run start")

if __name__ == "__main__":
    main()
