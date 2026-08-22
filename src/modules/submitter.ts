/**
 * Full OTP + CSRF submitter is applied via patches on the VM:
 *
 *   cd ~/rbx-enforcement-ban-tool-web
 *   python3 patches/join_submitter.py      # if starting from stub
 *   python3 patches/patch_csrf_inline.py   # XSRF refresh + SupportRequest
 *   bun run build && DASHBOARD_HOST=0.0.0.0 bun run start
 *
 * Real file markers: obtainAndValidateOtpSession, Refreshing XSRF token,
 * SupportRequest, Final support HTTP, otpSessionToken.
 *
 * Always use this repo (rbx-enforcement-ban-tool-web), not the old folder.
 */
export async function submitAppeal(): Promise<{ success: boolean; error?: string }> {
  throw new Error(
    "Full submitter not installed. Run: python3 patches/join_submitter.py && python3 patches/patch_csrf_inline.py",
  );
}
