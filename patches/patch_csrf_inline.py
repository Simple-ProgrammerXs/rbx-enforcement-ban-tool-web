#!/usr/bin/env python3
"""Surgical CSRF fix for src/modules/submitter.ts - run from repo root."""
from pathlib import Path
import sys

target = Path("src/modules/submitter.ts")
if not target.exists():
    print("Run from ~/rbx-enforcement-ban-tool-web", file=sys.stderr)
    sys.exit(1)

original = target.read_text()
if "Refreshing XSRF token for otp-service" in original:
    print("Already patched")
    sys.exit(0)

text = original

old_init = """    let csrfToken = supportResponse.headers.get(\"x-csrf-token\");
    if (!csrfToken) {
      csrfToken = extractCsrfToken(await supportResponse.text());
    }

    if (!csrfToken) {
      const logoutResponse = await fetcher(\"https://auth.roblox.com/v2/logout\", {
        method: \"POST\",
        headers: {
          \"content-type\": \"application/json;charset=UTF-8\",
          \"user-agent\": CHROME_UA,
          origin: \"https://www.roblox.com\",
          referer: \"https://www.roblox.com/\",
          cookie: serializeCookieJar(cookieJar),
        },
        body: \"{}\",
      });

      mergeCookiesFromHeaders(cookieJar, logoutResponse.headers);
      ensureBrowserCookies(cookieJar);
      csrfToken = logoutResponse.headers.get(\"x-csrf-token\");
    }

    if (!csrfToken) {
      return null;
    }"""

new_init = """    let csrfToken = supportResponse.headers.get(\"x-csrf-token\");
    if (!csrfToken) {
      csrfToken = extractCsrfToken(await supportResponse.text());
    }

    // Always probe auth.roblox.com for a CSRF token usable by apis.roblox.com
    {
      const logoutResponse = await fetcher(\"https://auth.roblox.com/v2/logout\", {
        method: \"POST\",
        headers: {
          \"content-type\": \"application/json;charset=UTF-8\",
          \"user-agent\": CHROME_UA,
          origin: \"https://www.roblox.com\",
          referer: \"https://www.roblox.com/\",
          cookie: serializeCookieJar(cookieJar),
          ...(csrfToken ? { \"x-csrf-token\": csrfToken } : {}),
        },
        body: \"{}\",
      });

      mergeCookiesFromHeaders(cookieJar, logoutResponse.headers);
      ensureBrowserCookies(cookieJar);
      const authCsrf = logoutResponse.headers.get(\"x-csrf-token\");
      if (authCsrf) {
        csrfToken = authCsrf;
      }
    }

    if (!csrfToken) {
      return null;
    }"""

if old_init not in text:
    print("ERROR: initSession block not found", file=sys.stderr)
    sys.exit(1)
text = text.replace(old_init, new_init, 1)

old_send = """  Logger.info(`${account.username}: Requesting email OTP via otp-service`);
  let sendResponse = await fetcher(SEND_CODE_URL, {
    method: \"POST\",
    headers: getOtpServiceHeaders(csrfToken, cookies),
    body: sendBody,
  });

  let nextCsrf = sendResponse.headers.get(\"x-csrf-token\") ?? csrfToken;
  let challengeHeaders = parseChallengeHeaders(sendResponse);

  // Captcha gate on sendCode
  if (sendResponse.status === 403 && challengeHeaders?.challengeType === \"captcha\") {
    const continued = await solveAndContinueCaptcha(
      account,
      fetcher,
      nextCsrf,
      cookies,
      challengeHeaders,
      captcha,
      proxy,
      \"Login\",
    );"""

new_send = """  Logger.info(`${account.username}: Requesting email OTP via otp-service`);
  let sendResponse = await fetcher(SEND_CODE_URL, {
    method: \"POST\",
    headers: getOtpServiceHeaders(csrfToken, cookies),
    body: sendBody,
  });

  let nextCsrf = sendResponse.headers.get(\"x-csrf-token\") ?? csrfToken;

  // Roblox often returns 403 XSRF token invalid with a fresh x-csrf-token header.
  if (sendResponse.status === 403 && !parseChallengeHeaders(sendResponse)) {
    const bodyText = await sendResponse.text();
    if (/xsrf\\s*token\\s*invalid/i.test(bodyText)) {
      const retryCsrf = nextCsrf || csrfToken;
      Logger.info(`${account.username}: Refreshing XSRF token for otp-service`);
      sendResponse = await fetcher(SEND_CODE_URL, {
        method: \"POST\",
        headers: getOtpServiceHeaders(retryCsrf, cookies),
        body: sendBody,
      });
      nextCsrf = sendResponse.headers.get(\"x-csrf-token\") ?? retryCsrf;
    } else {
      throw new Error(`otp-service sendCode HTTP 403: ${bodyText.slice(0, 300)}`);
    }
  }

  let challengeHeaders = parseChallengeHeaders(sendResponse);

  // Captcha gate on sendCode
  if (sendResponse.status === 403 && challengeHeaders?.challengeType === \"captcha\") {
    const continued = await solveAndContinueCaptcha(
      account,
      fetcher,
      nextCsrf,
      cookies,
      challengeHeaders,
      captcha,
      proxy,
      \"SupportRequest\",
    );"""

if old_send not in text:
    print("ERROR: sendCode block not found", file=sys.stderr)
    sys.exit(1)
text = text.replace(old_send, new_send, 1)

bak = target.with_suffix(".ts.bak-csrf")
bak.write_text(original)
target.write_text(text)
print(f"Backup: {bak}")
print(f"OK patched {target}")
print("Next: bun run build && DASHBOARD_HOST=0.0.0.0 bun run start")
