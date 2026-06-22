# ChatGPT Image Workflow

Use this reference whenever `codex-shengtu` is active.

## Directory Model

Create a unique `run_id` for every run:

```text
YYYYMMDD-HHMMSS-<thread_id_short>-<cwd_hash>
```

Use these values:

- `YYYYMMDD-HHMMSS`: local timestamp at task start.
- `thread_id_short`: first 8 characters of the current Codex thread id when available. If unavailable, use `manual`.
- `cwd_hash`: first 10 hex characters of the SHA-256 hash of the current working directory absolute path.

Temporary directory:

```text
${TMPDIR:-/tmp}/codex-shengtu/<cwd_hash>/<thread_id_short>/<run_id>/
```

Use the temporary directory for:

- raw browser downloads
- intermediate renames
- screenshots or debug captures
- in-progress manifest data

Final delivery directory:

- If `<cwd>/outputs/` exists, use `<cwd>/outputs/codex-shengtu-<run_id>/`.
- If this is a projectless Codex workspace under the user's `Documents/Codex/` directory, use `<cwd>/outputs/codex-shengtu-<run_id>/` and create `outputs/` if needed.
- Otherwise use `<cwd>/.codex-outputs/codex-shengtu-<run_id>/`.

Never store final deliverables only under `${TMPDIR}`.

## Seven-Day Final Delivery Cleanup

Final delivery directories are retained for 7 days. At the start of each `codex-shengtu` run, after the new `run_id` is known and directories are created, run the cleanup helper:

```bash
python3 "<skill_dir>/scripts/cleanup_deliveries.py" \
  --cwd "<cwd>" \
  --retention-days 7 \
  --current-run-id "<run_id>"
```

Rules:

- The helper uses `<skill_dir>/.state/final-delivery-cleanup.json` to run at most once every 7 days.
- It scans only `<cwd>/outputs/codex-shengtu-*` and `<cwd>/.codex-outputs/codex-shengtu-*`.
- It deletes only historical final delivery directories older than 7 days.
- It never deletes the current `run_id` directory.
- It never deletes non-`codex-shengtu-*` files or directories.
- It never deletes temporary run directories; those are governed by the per-run cleanup rules below.
- If cleanup fails, continue the image generation task and report the cleanup error briefly in the final response.

## Prompt Generation

Before opening Chrome:

1. Determine image count from the user request.
2. Create one prompt per output image.
3. Keep each prompt self-contained and specific enough for a single image.
4. For batch variations, vary only the requested dimensions such as scene, angle, product, style, or copy.
5. Save prompts to the final `prompts.md` and manifest.

Prompt file format:

```markdown
# codex-shengtu prompts

## image-001

<prompt text>

## image-002

<prompt text>
```

## Manifest

Write `manifest.json` with this shape:

```json
{
  "run_id": "YYYYMMDD-HHMMSS-threadhash-cwdhash",
  "cwd": "/absolute/current/working/directory",
  "cwd_hash": "abcdef1234",
  "thread_id_short": "019eeeac",
  "created_at": "2026-06-22T17:00:00+08:00",
  "backend": "chrome-chatgpt-web",
  "generator": "chatgpt",
  "status": "completed",
  "items": [
    {
      "index": 1,
      "prompt_id": "image-001",
      "prompt": "prompt text",
      "temp_path": "/tmp/.../raw/image-001.png",
      "final_path": "/project/outputs/codex-shengtu-.../image-001.png",
      "status": "completed",
      "error": null
    }
  ]
}
```

On failure, set run or item status to `failed` and include a short actionable error.

## Backend Selection

Use these backends in order:

1. `chrome-chatgpt-web`: use `chrome:control-chrome` with ChatGPT web.
2. `mac-chatgpt-app`: if Chrome automation is unavailable or cannot communicate with the Codex Chrome Extension, use `computer-use:computer-use` with the installed GPT/ChatGPT Mac app.

Do not use the built-in `image_gen` tool as a fallback.

## Chrome Automation

Use the `chrome:control-chrome` skill and follow its setup exactly.

Operational rules:

- Name the browser session with a short task-specific name.
- Open the ChatGPT web app in Chrome.
- Reuse the user's logged-in Chrome state.
- Prefer a new ChatGPT conversation for the run.
- Navigate to or select image generation mode if visible.
- If login, CAPTCHA, verification, or account prompts appear, stop and report the blocker.
- If Chrome, the Codex Chrome Extension, and the native host all check as installed but `agent.browsers.get("extension")` still reports the extension browser as unavailable, initialize the extension once through Chrome UI:
  - open the Chrome extensions menu
  - pin or open the Codex extension entry if it is available
  - retry the Chrome connection once
  - only then fall back to the GPT Mac App backend if the connection still fails

For each prompt:

1. Ensure the page is ready for a new input.
2. Paste the single prompt.
3. Submit it.
4. Wait until exactly one requested image is generated or visible.
5. Download or save the generated image into this run's temporary directory.
6. Confirm the file exists and has non-zero size.
7. Copy it to the final delivery directory with the normalized filename.
8. Update `manifest.json`.

Do not ask ChatGPT web to generate multiple images in one submission. Do not proceed to the next prompt until the current image is saved and validated.

## GPT Mac App Fallback

Use the installed GPT/ChatGPT Mac app only when Chrome automation is unavailable or blocked before image generation begins.

Operational rules:

- Use `computer-use:computer-use` for direct Mac UI operation.
- Open the GPT/ChatGPT Mac app from the local Applications folder or Spotlight.
- Use a new conversation when practical.
- If login, CAPTCHA, verification, permission prompts, or account prompts appear, stop and report the blocker.
- If `computer-use` reports that the GPT/ChatGPT app is not allowed for safety reasons, stop and report that the Mac app backend is unavailable in this environment.
- If saving an image requires a file picker, save into this run's temporary directory.
- If the app only supports drag/copy/export from the generated image, use the most reliable visible save/download/share action available and move the saved file into this run's temporary directory.
- If the user takes over the app, stop, preserve the temporary directory, and report the handoff.

For each prompt:

1. Ensure the app is ready for a new input.
2. Paste the single prompt.
3. Submit it.
4. Wait until one generated image is visible and generation is complete.
5. Save or export the image into this run's temporary directory.
6. Confirm the file exists and has non-zero size.
7. Copy it to the final delivery directory with the normalized filename.
8. Update `manifest.json` with `"backend": "mac-chatgpt-app"`.

Because the Mac app is controlled visually, capture a debug screenshot in the temporary directory when saving fails or the image cannot be located.

## Packaging

After all images are copied to the final directory:

1. Write or refresh `prompts.md`.
2. Write final `manifest.json` with `"status": "completed"`.
3. Create the zip inside the final directory:

```bash
(cd "<final_delivery_dir>" && zip -r "codex-shengtu-<run_id>.zip" .)
```

The zip must include images, `prompts.md`, and `manifest.json`.

## Cleanup

Successful run:

- Final response must reference the final delivery directory or zip path.
- After that final deliverable is confirmed on disk, delete only:

```text
${TMPDIR:-/tmp}/codex-shengtu/<cwd_hash>/<thread_id_short>/<run_id>/
```

- Remove empty parent directories under `${TMPDIR:-/tmp}/codex-shengtu/` only if they are empty.
- Never delete sibling run directories, other thread directories, or other project hash directories.

Failed or interrupted run:

- Keep the temporary directory.
- Include the temporary directory path and failure reason in the response.
- Close or finalize browser tabs according to the Chrome skill. Keep a handoff tab only when the user must continue login, CAPTCHA, or a blocked browser state.
- For GPT Mac App fallback, leave the app open only when the user must continue login, CAPTCHA, permission handling, or manual recovery.
