#!/usr/bin/env python3
import pathlib, urllib.request, sys
base = "https://raw.githubusercontent.com/Simple-ProgrammerXs/rbx-enforcement-ban-tool-web/main/patches/ts/"
target = pathlib.Path("src/modules/submitter.ts")
if not target.parent.is_dir():
    print("Run from repo root (rbx-enforcement-ban-tool-web)", file=sys.stderr)
    sys.exit(1)
parts = []
for i in range(1, 13):
    url = base + f"part{i:02d}.txt"
    print("fetch", url)
    parts.append(urllib.request.urlopen(url, timeout=30).read().decode())
text = "".join(parts)
if "obtainAndValidateOtpSession" not in text:
    print("BAD join — missing OTP symbols", file=sys.stderr)
    sys.exit(1)
if target.exists():
    target.with_suffix(".ts.bak-otp").write_bytes(target.read_bytes())
target.write_text(text)
print(f"OK wrote {target} ({len(text)} chars)")
print("Next: bun run build && DASHBOARD_HOST=0.0.0.0 bun run start")
