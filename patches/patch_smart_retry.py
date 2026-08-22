#!/usr/bin/env python3
"""Install smart retry policy into src/modules/submitter.ts

Policy:
  - HTTP 429 / rate limit  → stop remaining attempts immediately
  - CAPTCHA UNSOLVABLE     → at most 1 more try after ~2 min (new proxy)
  - other captcha fails    → at most 1 more try after ~30s
  - session / network      → short exponential backoff
  - else                   → one short retry only
"""
from pathlib import Path
import sys

target = Path("src/modules/submitter.ts")
if not target.exists():
    print("Run from ~/rbx-enforcement-ban-tool-web", file=sys.stderr)
    sys.exit(1)

text = target.read_text()
if "function smartBackoffMs" in text and "smart-retry class=" in text:
    print("Already has smart retry policy")
    sys.exit(0)

original = text

HELPERS = r'''
/** Classify submit errors so we backoff instead of burning captcha/429 quota. */
type RetryClass =
  | "rate_limit"
  | "captcha_unsolvable"
  | "captcha_other"
  | "session"
  | "transient"
  | "other";

function classifySubmitError(message: string): RetryClass {
  const m = message.toLowerCase();
  if (
    m.includes("http 429") ||
    m.includes(" 429:") ||
    m.includes("rate limit") ||
    m.includes("too many requests")
  ) {
    return "rate_limit";
  }
  if (
    m.includes("unsolvable") ||
    m.includes("workers could not solve") ||
    m.includes("error_captcha_unsolvable")
  ) {
    return "captcha_unsolvable";
  }
  if (
    m.includes("2captcha") ||
    m.includes("captcha") ||
    m.includes("cds") ||
    m.includes("funbypass") ||
    m.includes("classification error")
  ) {
    return "captcha_other";
  }
  if (
    m.includes("csrf") ||
    m.includes("xsrf") ||
    m.includes("session") ||
    m.includes("initialize roblox")
  ) {
    return "session";
  }
  if (
    m.includes("timeout") ||
    m.includes("econn") ||
    m.includes("network") ||
    m.includes("fetch failed") ||
    m.includes("socket")
  ) {
    return "transient";
  }
  return "other";
}

/**
 * Smart backoff:
 * - rate_limit: stop remaining attempts (wait for next worker cycle)
 * - captcha_unsolvable: at most 1 retry after ~2 min (new proxy)
 * - captcha_other: at most 1 retry after ~30s
 * - session/transient: short exponential backoff
 * - other: one short retry only
 * Returns null = do not retry.
 */
function smartBackoffMs(classification: RetryClass, attempt: number): number | null {
  switch (classification) {
    case "rate_limit":
      return null;
    case "captcha_unsolvable":
      return attempt === 0 ? 120_000 : null;
    case "captcha_other":
      return attempt === 0 ? 30_000 : null;
    case "session":
    case "transient":
      return 2_000 * 2 ** attempt;
    case "other":
    default:
      return attempt === 0 ? 5_000 : null;
  }
}

'''

# Insert helpers after shuffleProxies
anchor = "function shuffleProxies(proxies: string[]): string[] {"
if "function smartBackoffMs" not in text:
    idx = text.find(anchor)
    if idx < 0:
        print("ERROR: shuffleProxies not found", file=sys.stderr)
        sys.exit(1)
    close = text.find("\n}\n", idx)
    if close < 0:
        print("ERROR: could not find end of shuffleProxies", file=sys.stderr)
        sys.exit(1)
    insert_at = close + 3
    text = text[:insert_at] + "\n" + HELPERS + text[insert_at:]

old_session = """      Logger.error(`${account.username}: ${lastError}`);
      await closeDispatcher(dispatcher);
      if (attempt < maxAttempts - 1) {
        await sleep(2000 * 2 ** attempt);
      }
      continue;
    }"""

new_session = """      Logger.error(`${account.username}: ${lastError}`);
      await closeDispatcher(dispatcher);
      const waitMs = smartBackoffMs("session", attempt);
      if (waitMs === null || attempt >= maxAttempts - 1) {
        break;
      }
      Logger.info(
        `${account.username}: smart-retry session fail — wait ${(waitMs / 1000).toFixed(0)}s then new proxy`,
      );
      await sleep(waitMs);
      continue;
    }"""

if old_session in text:
    text = text.replace(old_session, new_session, 1)
else:
    print("WARN: session-fail block not matched (may already be patched)")

old_catch = """    } catch (error) {
      const messageText = error instanceof Error ? error.message : "Unknown submitter error";
      lastError = messageText;
      Logger.error(`${account.username}: ${messageText}`);
      if (attempt < maxAttempts - 1) {
        await sleep(2000 * 2 ** attempt);
      }
    } finally {
      await closeDispatcher(dispatcher);
    }
  }

  return { success: false, error: lastError || "Submission failed" };
}"""

new_catch = """    } catch (error) {
      const messageText = error instanceof Error ? error.message : "Unknown submitter error";
      lastError = messageText;
      Logger.error(`${account.username}: ${messageText}`);

      const classification = classifySubmitError(messageText);
      const waitMs = smartBackoffMs(classification, attempt);

      if (waitMs === null || attempt >= maxAttempts - 1) {
        if (classification === "rate_limit") {
          Logger.info(
            `${account.username}: smart-retry stop — rate limited (429). Skip remaining attempts; wait for next worker cycle.`,
          );
        } else if (classification === "captcha_unsolvable") {
          Logger.info(
            `${account.username}: smart-retry stop — captcha UNSOLVABLE. Not burning more solver credits.`,
          );
        } else if (waitMs === null) {
          Logger.info(
            `${account.username}: smart-retry stop — class=${classification}, no further attempts.`,
          );
        }
        break;
      }

      Logger.info(
        `${account.username}: smart-retry class=${classification} — wait ${(waitMs / 1000).toFixed(0)}s, then try new proxy (${attempt + 2}/${maxAttempts})`,
      );
      await sleep(waitMs);
    } finally {
      await closeDispatcher(dispatcher);
    }
  }

  return { success: false, error: lastError || "Submission failed" };
}"""

if old_catch in text:
    text = text.replace(old_catch, new_catch, 1)
elif "smart-retry class=" in text:
    print("Catch block already smart-retry")
else:
    print("ERROR: catch block not matched — file may differ from expected", file=sys.stderr)
    sys.exit(1)

if text == original:
    print("No changes applied")
    sys.exit(1)

bak = target.with_suffix(".ts.bak-smart-retry")
bak.write_text(original)
target.write_text(text)
print(f"Backup: {bak}")
print(f"OK patched {target}")
print("Policy:")
print("  429          → stop immediately")
print("  UNSOLVABLE   → max 1 retry after 2 min + new proxy")
print("  other captcha→ max 1 retry after 30s")
print("  session/net  → short exponential backoff")
print("Next: bun run build && DASHBOARD_HOST=0.0.0.0 bun run start")
print("Optional: set same_email_submission_delay_minutes to 30 in config.json")
