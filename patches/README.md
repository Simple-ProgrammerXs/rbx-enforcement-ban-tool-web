# Patches

## Full submitter (OTP + CSRF)

Rebuild `src/modules/submitter.ts` from base64 parts:

```bash
cd ~/rbx-enforcement-ban-tool-web
python3 patches/join_submitter.py
bun run build
DASHBOARD_HOST=0.0.0.0 bun run start
```

Includes:
- otp-service sendCode / validateCode
- XSRF refresh for apis.roblox.com
- SupportRequest captcha actionType
- IMAP OTP poll
- SOCKS5 + HTTP proxy support
