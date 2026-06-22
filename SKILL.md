---
name: codex-shengtu
description: Use only when the user explicitly asks to use "codex生图", "codex-shengtu", "Codex 生图", "GPT 网页版生图", "ChatGPT web image generation", or asks to generate images through ChatGPT Web/Mac App instead of Codex built-in image generation. Do not use for ordinary image generation requests that do not explicitly name this skill or the ChatGPT web/app backend. This skill makes Codex write one prompt per requested image, then use Chrome automation with ChatGPT web first, falling back to GPT Mac App plus Computer Use when Chrome automation is unavailable, to generate, save, package, and clean up images with project-isolated temporary storage.
---

# Codex Shengtu

Generate images through ChatGPT instead of the built-in `image_gen` tool.

## Hard Rules

- Use this skill only when the user explicitly names `codex生图`, `codex-shengtu`, `Codex 生图`, `GPT 网页版生图`, or explicitly asks for ChatGPT Web/Mac App image generation.
- For ordinary requests such as "生成图片", "画一张图", or "帮我生图" that do not explicitly name this skill or the ChatGPT web/app backend, do not use this skill; let Codex use its normal image generation behavior.
- Do not call the built-in `image_gen` tool while this skill is active.
- Prefer `chrome:control-chrome` with the ChatGPT web app so Chrome can reuse the user's ChatGPT login state.
- If Chrome automation is unavailable or cannot communicate with the Codex Chrome Extension, use the installed GPT/ChatGPT Mac app through `computer-use:computer-use` as the fallback execution backend.
- Generate exactly one final prompt per requested image.
- Submit exactly one image prompt at a time to the active ChatGPT backend.
- For batch requests, repeat the single-image web workflow until every requested image is complete.
- Do not switch to built-in image generation after any ChatGPT backend failure. Stop and report the blocker.
- Close browser tabs or app windows created for a successful task before finishing when it is safe to do so.
- Delete only this run's temporary directory after the final answer references the delivered directory or zip file.
- Run the final-delivery cleanup check at most once every 7 days. It may delete only historical `codex-shengtu-*` final delivery directories older than 7 days, never the current run directory.

## Workflow

1. Read `references/web-gpt-image-workflow.md` before any browser or app action.
2. Determine the requested image count. If unspecified, default to one image.
3. Create one production-ready prompt per image. Keep prompts independent; do not ask ChatGPT web to create multiple images from one prompt.
4. Create the isolated run directories described in the reference.
5. Run the 7-day final-delivery cleanup check described in the reference, excluding the current `run_id`.
6. Try Chrome automation first. If Chrome automation is unavailable, switch to the GPT Mac App fallback described in the reference.
7. Open the selected ChatGPT backend, enter image generation mode if needed, and generate each image sequentially.
8. Save each generated image into the run temporary directory, validate that it exists and is non-empty, then copy it into the final delivery directory as `image-001.png`, `image-002.png`, and so on.
9. Write `prompts.md` and `manifest.json` in the final delivery directory.
10. Create `codex-shengtu-<run_id>.zip` in the final delivery directory.
11. Reference the final directory or zip in the final response.
12. After the final deliverable is safely written and referenced, remove only this run's temporary directory.

## Failure Handling

Stop and report the exact blocker if the active ChatGPT backend shows any of these states:

- login required
- CAPTCHA or human verification
- permission prompt that needs user approval
- ChatGPT cannot enter image generation mode
- generated image cannot be saved or located
- user takes over the browser or app session

When stopped, preserve this run's temporary directory and include its path in the response for recovery.

## Output Contract

Every successful run must deliver:

- `image-001.png`, `image-002.png`, ... for all generated images
- `prompts.md`
- `manifest.json`
- `codex-shengtu-<run_id>.zip`

Do not edit project `.gitignore` automatically. If the fallback final directory is `.codex-outputs/`, mention that the user may want to ignore it in git.
