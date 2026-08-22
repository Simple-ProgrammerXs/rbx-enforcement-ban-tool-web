# Patches — rbx-enforcement-ban-tool-web

## Install full submitter (OTP + CSRF) on the VM

**Preferred (one script, embeds full file):**

```bash
cd ~/rbx-enforcement-ban-tool-web

# If you already have a working patched submitter on the VM, skip this.
# Otherwise apply the surgical CSRF patch (works on the joined OTP submitter):
curl -fsSL -o patches/patch_csrf_inline.py \
  https://raw.githubusercontent.com/Simple-ProgrammerXs/rbx-enforcement-ban-tool-web/main/patches/patch_csrf_inline.py
python3 patches/patch_csrf_inline.py

bun run build
DASHBOARD_HOST=0.0.0.0 bun run start
```

**From scratch (join base64 parts):**

```bash
cd ~/rbx-enforcement-ban-tool-web
python3 patches/join_submitter.py   # needs complete patches/ts/b64_*.txt
python3 patches/patch_csrf_inline.py
bun run build
DASHBOARD_HOST=0.0.0.0 bun run start
```

## What the full submitter includes

- `otp-service/v1/sendCode` + `validateCode`
- XSRF refresh (`auth.roblox.com` probe + retry on invalid token)
- Captcha `actionType: SupportRequest`
- IMAP OTP poll (`fetchOtpCode`)
- SOCKS5 + HTTP sticky proxies
- Support form POST with `otpSessionToken`

## Important

Always run from **`~/rbx-enforcement-ban-tool-web`**, not the old `rbx-enforcement-ban-tool` folder.

Captcha success depends on your solver provider (CDS / 2captcha / funbypass) and residential proxies.
