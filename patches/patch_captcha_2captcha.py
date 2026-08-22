#!/usr/bin/env python3
"""Optimize captcha.ts for 2Captcha Roblox FunCaptcha success rates."""
from pathlib import Path
import sys

target = Path("src/modules/captcha.ts")
if not target.exists():
    print("Run from ~/rbx-enforcement-ban-tool-web", file=sys.stderr)
    sys.exit(1)

text = target.read_text()
original = text

# 1) Subdomain must be HOST only (no https://) — critical for 2Captcha
text = text.replace(
    'export const ROBLOX_ARKOSE_SUBDOMAIN = "https://roblox-api.arkoselabs.com";',
    'export const ROBLOX_ARKOSE_SUBDOMAIN = "roblox-api.arkoselabs.com";',
)

# 2) Page URL should match support flow
text = text.replace(
    'export const ROBLOX_WEBSITE_URL = "https://www.roblox.com/";',
    'export const ROBLOX_WEBSITE_URL = "https://www.roblox.com/support";',
)

# 3) Add matching userAgent to 2Captcha task
old_task = """    const task: Record<string, unknown> = {
      type: proxy ? "FunCaptchaTask" : "FunCaptchaTaskProxyless",
      websiteURL: ROBLOX_WEBSITE_URL,
      websitePublicKey: ROBLOX_SITE_KEY,
      funcaptchaApiJSSubdomain: ROBLOX_ARKOSE_SUBDOMAIN,
      data: JSON.stringify({ blob }),
    };"""

new_task = """    const task: Record<string, unknown> = {
      type: proxy ? "FunCaptchaTask" : "FunCaptchaTaskProxyless",
      websiteURL: ROBLOX_WEBSITE_URL,
      websitePublicKey: ROBLOX_SITE_KEY,
      funcaptchaApiJSSubdomain: ROBLOX_ARKOSE_SUBDOMAIN,
      data: JSON.stringify({ blob }),
      // Must match the UA used in submitter requests
      userAgent: `Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/${BROWSER_VERSION}.0.0.0 Safari/537.36`,
    };"""

if old_task in text:
    text = text.replace(old_task, new_task, 1)

if text == original:
    print("No changes applied (already patched or unexpected file)")
    sys.exit(0)

bak = target.with_suffix(".ts.bak-2captcha")
bak.write_text(original)
target.write_text(text)
print(f"Backup: {bak}")
print(f"OK patched {target}")
print("Changes:")
print("  - funcaptchaApiJSSubdomain: host only (no https://)")
print("  - websiteURL: https://www.roblox.com/support")
print("  - userAgent: Chrome matching BROWSER_VERSION")
print("Next: bun run build && DASHBOARD_HOST=0.0.0.0 bun run start")
