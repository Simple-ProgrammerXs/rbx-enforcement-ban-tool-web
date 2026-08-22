# OTP submitter patch (rbx-enforcement-ban-tool-web)

## Install full modern OTP submitter on the VM

```bash
cd ~/rbx-enforcement-ban-tool-web
curl -fsSL https://raw.githubusercontent.com/Simple-ProgrammerXs/rbx-enforcement-ban-tool-web/main/patches/join_submitter.py -o join_submitter.py
python3 join_submitter.py
bun run build
DASHBOARD_HOST=0.0.0.0 bun run start
```

This downloads `patches/ts/part01.txt` … `part12.txt`, joins them into `src/modules/submitter.ts` (otp-service sendCode / validateCode / otpSessionToken flow), and backs up any previous file to `submitter.ts.bak-otp`.
