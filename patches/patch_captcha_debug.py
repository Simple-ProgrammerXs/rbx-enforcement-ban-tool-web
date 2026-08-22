#!/usr/bin/env python3
"""Add [captcha-debug] HTTP/solver logs to src/modules/captcha.ts"""
from pathlib import Path
import sys

target = Path("src/modules/captcha.ts")
if not target.exists():
    print("Run from ~/rbx-enforcement-ban-tool-web", file=sys.stderr)
    sys.exit(1)

text = target.read_text()
if "function debugCaptcha" in text and "[captcha-debug] 2captcha taskId=" in text:
    print("Already has captcha-debug logging")
    sys.exit(0)

original = text

needle = """function safeDetails(value: string): string {
  return value.slice(0, 200);
}"""
helper = """function safeDetails(value: string): string {
  return value.slice(0, 200);
}

/** Verbose captcha/solver HTTP debug (truncated). */
function debugCaptcha(label: string, data: unknown): void {
  try {
    const raw = typeof data === "string" ? data : JSON.stringify(data);
    Logger.info(`[captcha-debug] ${label}: ${raw.slice(0, 800)}`);
  } catch {
    Logger.info(`[captcha-debug] ${label}: <unserializable>`);
  }
}"""
if "function debugCaptcha" not in text:
    if needle not in text:
        print("ERROR: safeDetails not found", file=sys.stderr)
        sys.exit(1)
    text = text.replace(needle, helper, 1)

old_create = """    const createResponse = await fetch(`${TWOCAPTCHA_BASE_URL}/createTask`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ clientKey: apiKey, task }),
    });

    const createdResponse = await readJsonResponse<CaptchaCreateTaskResponse>(createResponse);
    if (!createResponse.ok) {
      return {
        success: false,
        error: `2Captcha createTask HTTP ${createResponse.status}: ${safeDetails(createdResponse.raw)}`,
        durationMs: Date.now() - startedAt,
        provider: "2captcha",
      };
    }

    const created = createdResponse.data;
    if (!created) {
      return {
        success: false,
        error: `2Captcha createTask returned invalid JSON: ${safeDetails(createdResponse.raw)}`,
        durationMs: Date.now() - startedAt,
        provider: "2captcha",
      };
    }

    if (created.errorId && created.errorId !== 0) {
      return {
        success: false,
        error: `2Captcha createTask failed: ${errorFromCaptchaApi(created, "unknown error")}`,
        durationMs: Date.now() - startedAt,
        provider: "2captcha",
      };
    }

    const taskId = created.taskId?.toString();
    if (!taskId) {
      return {
        success: false,
        error: `2Captcha createTask missing taskId: ${safeDetails(createdResponse.raw)}`,
        durationMs: Date.now() - startedAt,
        provider: "2captcha",
      };
    }"""

new_create = """    const debugTask = {
      type: task.type,
      websiteURL: task.websiteURL,
      websitePublicKey: task.websitePublicKey,
      funcaptchaApiJSSubdomain: task.funcaptchaApiJSSubdomain,
      hasBlob: Boolean(blob),
      blobLen: blob.length,
      proxyType: task.proxyType,
      proxyAddress: task.proxyAddress,
      proxyPort: task.proxyPort,
      hasProxyAuth: Boolean(task.proxyLogin),
    };
    debugCaptcha("2captcha createTask request", debugTask);

    const createResponse = await fetch(`${TWOCAPTCHA_BASE_URL}/createTask`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ clientKey: apiKey, task }),
    });

    const createdResponse = await readJsonResponse<CaptchaCreateTaskResponse>(createResponse);
    debugCaptcha(`2captcha createTask HTTP ${createResponse.status}`, createdResponse.raw);

    if (!createResponse.ok) {
      return {
        success: false,
        error: `2Captcha createTask HTTP ${createResponse.status}: ${safeDetails(createdResponse.raw)}`,
        durationMs: Date.now() - startedAt,
        provider: "2captcha",
      };
    }

    const created = createdResponse.data;
    if (!created) {
      return {
        success: false,
        error: `2Captcha createTask returned invalid JSON: ${safeDetails(createdResponse.raw)}`,
        durationMs: Date.now() - startedAt,
        provider: "2captcha",
      };
    }

    if (created.errorId && created.errorId !== 0) {
      debugCaptcha("2captcha createTask error payload", created);
      return {
        success: false,
        error: `2Captcha createTask failed: ${errorFromCaptchaApi(created, "unknown error")}`,
        durationMs: Date.now() - startedAt,
        provider: "2captcha",
      };
    }

    const taskId = created.taskId?.toString();
    if (!taskId) {
      return {
        success: false,
        error: `2Captcha createTask missing taskId: ${safeDetails(createdResponse.raw)}`,
        durationMs: Date.now() - startedAt,
        provider: "2captcha",
      };
    }

    Logger.info(`[captcha-debug] 2captcha taskId=${taskId}`);"""

if old_create not in text:
    print("ERROR: 2Captcha createTask block not found (file may differ)", file=sys.stderr)
    sys.exit(1)
text = text.replace(old_create, new_create, 1)

old_err = """      if (checked.errorId && checked.errorId !== 0) {
        return {
          success: false,
          error: `2Captcha solve failed: ${errorFromCaptchaApi(checked, "unknown error")}`,
          durationMs: Date.now() - startedAt,
          taskId,
          provider: "2captcha",
        };
      }"""

new_err = """      if (checked.errorId && checked.errorId !== 0) {
        debugCaptcha(`2captcha getTaskResult error taskId=${taskId}`, checked);
        return {
          success: false,
          error: `2Captcha solve failed: ${errorFromCaptchaApi(checked, "unknown error")} (taskId=${taskId})`,
          durationMs: Date.now() - startedAt,
          taskId,
          provider: "2captcha",
        };
      }"""

if old_err not in text:
    print("ERROR: getTaskResult error block not found", file=sys.stderr)
    sys.exit(1)
text = text.replace(old_err, new_err, 1)

bak = target.with_suffix(".ts.bak-debug")
bak.write_text(original)
target.write_text(text)
print(f"Backup: {bak}")
print(f"OK patched {target}")
print("Look for lines: [captcha-debug]")
print("Next: bun run build && DASHBOARD_HOST=0.0.0.0 bun run start")
