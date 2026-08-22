# rbx-enforcement-ban-tool-web

Copy of [Simple-ProgrammerXs/rbx-enforcement-ban-tool](https://github.com/Simple-ProgrammerXs/rbx-enforcement-ban-tool) (OTP-enabled fork of the RoAppeal enforcement ban appeal tool).

Prepared as a working tree for web / Vercel work.

## Full source mirror

This repo was created empty and partially seeded. To push the **complete** tree from the source repo (recommended):

```bash
git clone https://github.com/Simple-ProgrammerXs/rbx-enforcement-ban-tool.git
cd rbx-enforcement-ban-tool
git remote set-url origin https://github.com/Simple-ProgrammerXs/rbx-enforcement-ban-tool-web.git
git push -u origin main --force
```

That overwrites this repo with a full copy including OTP support (`src/modules/otpFetcher.ts` + updated `submitter.ts`).

## What the source includes

- Email OTP challenge handling for Roblox support form submissions
- CAPTCHA solving, IMAP monitoring, AI appeal drafts, local dashboard
- Bun + TypeScript stack

Not affiliated with Roblox Corporation.
