#!/usr/bin/env python3
"""Switch submitter.ts to support-first flow (old RAR tool order).

Order:
  POST /support → captcha if 403 → email OTP if challenged → captcha again if needed
  Soft body "OTP verification required" → one otp-service fallback
"""
from pathlib import Path
import sys
import re

target = Path("src/modules/submitter.ts")
if not target.exists():
    print("Run from ~/rbx-enforcement-ban-tool-web", file=sys.stderr)
    sys.exit(1)

text = target.read_text()
if "Support-first submit (captcha \u2192 OTP if asked)" in text or "Support-first submit (captcha" in text:
    print("Already support-first")
    sys.exit(0)

original = text

NEW_TRY = r'''    try {
      let csrfToken = session.csrfToken;
      const cookies = session.cookies;

      // ── Support-first (matches browser + old pre-OTP tool order) ────────────
      // 1) POST /support
      // 2) captcha if 403
      // 3) email OTP challenge if Roblox asks
      // 4) another captcha if needed
      // Soft OTP body ("OTP verification required") → fall back to otp-service once.
      Logger.info(`${account.username}: Support-first submit (captcha → OTP if asked)`);

      let payload = buildSupportPayload(account, message);
      let requestBody = JSON.stringify(payload);

      let supportResponse = await fetcher(SUPPORT_URL, {
        method: "POST",
        headers: getApiHeaders(csrfToken, cookies),
        body: requestBody,
      });

      {
        const supportCsrf = supportResponse.headers.get("x-csrf-token");
        if (supportCsrf) {
          csrfToken = supportCsrf;
        }
      }

      let usedOtpServiceFallback = false;

      for (let round = 0; round < 6; round += 1) {
        // Success path
        if (supportResponse.status === 200) {
          const body = await readRobloxBody(supportResponse);

          if (body.requiresOtp && !usedOtpServiceFallback) {
            Logger.info(
              `${account.username}: Soft OTP required in body — falling back to otp-service once`,
            );
            usedOtpServiceFallback = true;
            const otpResult = await obtainAndValidateOtpSession(
              account,
              fetcher,
              csrfToken,
              cookies,
              captcha,
              proxy,
            );
            csrfToken = otpResult.csrfToken;
            payload = buildSupportPayload(account, message, otpResult.otpSessionToken);
            requestBody = JSON.stringify(payload);
            supportResponse = await fetcher(SUPPORT_URL, {
              method: "POST",
              headers: getApiHeaders(csrfToken, cookies),
              body: requestBody,
            });
            const c = supportResponse.headers.get("x-csrf-token");
            if (c) {
              csrfToken = c;
            }
            continue;
          }

          if (body.success === false) {
            throw new Error(
              body.message || body.text.slice(0, 300) || "Roblox rejected the submission",
            );
          }

          Logger.success(`${account.username}: Submitted appeal (support-first)`);
          return { success: true };
        }

        const challenge = parseChallengeHeaders(supportResponse);
        const challengeType = (challenge?.challengeType ?? "").toLowerCase();

        // Captcha challenge (same order as old RAR tool)
        if (
          supportResponse.status === 403 &&
          challenge &&
          (challengeType === "captcha" || challengeType.includes("captcha"))
        ) {
          Logger.info(`${account.username}: Support captcha challenge (round ${round + 1})`);
          const continued = await solveAndContinueCaptcha(
            account,
            fetcher,
            csrfToken,
            cookies,
            challenge,
            captcha,
            proxy,
            "SupportRequest",
          );
          csrfToken = continued.csrfToken;

          supportResponse = await fetcher(SUPPORT_URL, {
            method: "POST",
            headers: getChallengeSubmitHeaders(
              csrfToken,
              cookies,
              challenge.challengeId,
              challenge.challengeType,
              continued.continueMetadataB64,
              String(round + 1),
            ),
            body: requestBody,
          });

          const retryCsrf = supportResponse.headers.get("x-csrf-token");
          if (retryCsrf) {
            csrfToken = retryCsrf;
          }
          continue;
        }

        // Email OTP challenge (browser: captcha → OTP popup)
        if (challenge && isEmailOtpChallenge(challenge.challengeType)) {
          Logger.info(`${account.username}: Email OTP challenge on support (round ${round + 1})`);
          const otpSentAt = Date.now();
          const otpResult = await handleOtpChallenge(
            account,
            fetcher,
            csrfToken,
            cookies,
            challenge,
            requestBody,
            otpSentAt,
          );
          supportResponse = otpResult.response;
          csrfToken = otpResult.csrfToken;
          continue;
        }

        // Exhausted known challenge types
        const body = await readRobloxBody(supportResponse);
        throw new Error(
          `Final support HTTP ${supportResponse.status}: ${body.text.slice(0, 300) || body.message || ""}`,
        );
      }

      throw new Error("Support-first challenge loop exceeded max rounds");
    } catch (error) {
'''

pattern = re.compile(
    r"    try \{\n"
    r"      let csrfToken = session\.csrfToken;\n"
    r"      const cookies = session\.cookies;\n"
    r".*?"
    r"    \} catch \(error\) \{",
    re.DOTALL,
)

m = pattern.search(text)
if not m:
    print("ERROR: could not locate submitAppeal try block", file=sys.stderr)
    sys.exit(1)

block = m.group(0)
if "session.csrfToken" not in block:
    print("ERROR: unexpected block", file=sys.stderr)
    sys.exit(1)

text = text[: m.start()] + NEW_TRY + text[m.end() :]

bak = target.with_suffix(".ts.bak-support-first")
bak.write_text(original)
target.write_text(text)
print(f"Backup: {bak}")
print(f"OK patched {target}")
print("Flow: POST support → captcha → OTP if asked → captcha again if needed")
print("Next: bun run build && DASHBOARD_HOST=0.0.0.0 bun run start")
print("Look for log: Support-first submit (captcha → OTP if asked)")
