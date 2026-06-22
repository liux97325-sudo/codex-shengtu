# codex-shengtu

![codex-shengtu hero](docs/assets/hero.png)

`codex-shengtu` 是一个 Codex 全局技能，用来让 Codex **只负责产出图片提示词**，再通过 ChatGPT 网页逐张生成图片、下载图片、整理交付文件，并在任务完成后清理临时目录。

这个技能适合你希望避开 Codex 内置 `image_gen`，改用自己 ChatGPT 网页登录态进行图片生成的场景。

## 功能概览

- Codex 只写提示词，不调用内置 `image_gen`。
- 默认使用 Chrome + ChatGPT Web，复用用户 Chrome 中的 ChatGPT 登录状态。
- Chrome 自动化不可用时，可尝试 GPT/ChatGPT Mac App + Computer Use 备用流程。
- 批量生图时，每张图生成独立提示词，每次只向 ChatGPT 提交一张。
- 每次运行使用独立 `run_id`，避免不同项目、线程、批量任务互相污染。
- 成功交付后自动删除本次临时目录。
- 最终交付目录保留 7 天，技能运行时最多每 7 天自动清理一次历史交付目录。
- 交付内容包含图片、`prompts.md`、`manifest.json` 和 zip 包。

## 示例输出

![sample output](docs/assets/sample-output.png)

成功任务会生成类似这样的目录：

```text
outputs/codex-shengtu-20260622-181039-019eeeac-e206624e75/
├── image-001.png
├── prompts.md
├── manifest.json
└── codex-shengtu-20260622-181039-019eeeac-e206624e75.zip
```

## 安装

### 方式一：直接 clone 到 Codex skills 目录

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
git clone https://github.com/liux97325-sudo/codex-shengtu.git \
  "${CODEX_HOME:-$HOME/.codex}/skills/codex-shengtu"
```

然后重启 Codex，或开启一个新的 Codex 对话，让技能列表重新加载。

### 方式二：手动复制

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills/codex-shengtu"
cp -R SKILL.md agents references scripts \
  "${CODEX_HOME:-$HOME/.codex}/skills/codex-shengtu/"
```

## 触发方式

这个技能默认不接管普通生图请求。只有明确提到 `codex生图`、`codex-shengtu`、`GPT 网页版生图`、`ChatGPT Web 生图` 或明确要求通过 ChatGPT 网页/Mac App 生图时才应触发。

普通表达，例如：

```text
生成一张苹果图片
画一张海报
帮我生图
```

应该继续使用 Codex 原来的默认生图逻辑，而不是这个 skill。

在 Codex 中使用这些表达才触发：

```text
用 codex生图 生成一张苹果图片
用 codex生图 批量生成 3 张商品海报
GPT 网页版生图：一张 1:1 方图
使用 codex-shengtu 生成一张自然光下的生活方式摄影
```

## 工作流程

1. Codex 解析用户需求和图片数量。
2. Codex 为每张图片写一个独立、完整的提示词。
3. 技能创建隔离运行目录和最终交付目录。
4. 技能执行 7 天历史交付目录清理检查。
5. Chrome 自动化打开 ChatGPT Web。
6. 如果 Chrome 扩展通信失败，先初始化 Codex Chrome Extension 并重试。
7. 每次只提交一张图片提示词。
8. 等待 ChatGPT 生成图片。
9. 下载并校验图片非空。
10. 复制图片到最终交付目录。
11. 写入 `prompts.md` 和 `manifest.json`。
12. 打包 zip。
13. 成功交付后删除本次临时目录。

## 目录与隔离策略

每次运行都会创建唯一 `run_id`：

```text
YYYYMMDD-HHMMSS-<thread_id_short>-<cwd_hash>
```

临时目录：

```text
${TMPDIR:-/tmp}/codex-shengtu/<cwd_hash>/<thread_id_short>/<run_id>/
```

最终交付目录：

```text
<cwd>/outputs/codex-shengtu-<run_id>/
```

如果当前项目没有 `outputs/`，且不是 Codex projectless 目录，则使用：

```text
<cwd>/.codex-outputs/codex-shengtu-<run_id>/
```

## 自动清理规则

成功运行后：

- 删除本次 `${TMPDIR}/codex-shengtu/.../<run_id>/` 临时目录。
- 保留最终交付目录和 zip 包，方便用户查看、下载或归档。

历史最终交付目录：

- 保留 7 天。
- 技能每次运行时都会调用清理检查。
- 清理检查最多每 7 天真正执行一次。
- 只删除当前项目下超过 7 天的 `codex-shengtu-*` 历史交付目录。
- 不删除当前 `run_id`。
- 不删除非 `codex-shengtu-*` 文件或目录。

失败或中断时：

- 保留本次临时目录。
- 在最终回复中报告临时目录路径和失败原因。
- 这样可以继续排查登录、验证码、权限、下载失败等问题。

## Chrome 自动化要求

推荐后端是 Chrome + ChatGPT Web。需要：

- 已安装 Google Chrome。
- Chrome 中已登录 ChatGPT。
- 已安装并启用 Codex Chrome Extension。
- Codex Chrome Extension 的 native host manifest 正常。

如果 Chrome、扩展和 native host 都显示正常，但 Codex 仍无法连接扩展，技能会按规则尝试：

1. 打开 Chrome 扩展菜单。
2. 固定或打开 Codex 扩展。
3. 再重试一次扩展连接。

这一步可以解决扩展安装后没有完成初始化的情况。

## GPT Mac App 备用流程

如果 Chrome 自动化不可用，技能可以尝试 GPT/ChatGPT Mac App + Computer Use。

注意：

- 这个后端依赖屏幕识别和 UI 操作，稳定性低于 Chrome Web。
- 某些 Codex 环境会禁止 `computer-use` 控制 `com.openai.chat`。
- 如果被工具安全策略禁止，技能会停止并报告原因，不会改用内置 `image_gen`。

## 安全边界和注意事项

- 本技能不会读取 Chrome cookie、密码、localStorage 或其它会话存储。
- 本技能不会绕过登录、验证码、权限确认或安全拦截。
- 遇到登录、验证码、人机验证、权限确认时会暂停并让用户处理。
- 本技能不会自动修改项目 `.gitignore`。
- 本技能不会把最终交付物只放在系统临时目录。
- 本技能不会在失败后自动删除调试文件，避免丢失排查线索。
- 本技能不会把多张图片合并成一个 ChatGPT 请求。
- 本技能不会在 ChatGPT Web 失败后切换到 Codex 内置 `image_gen`。

## 验证

安装或修改后可以运行：

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py" \
  "${CODEX_HOME:-$HOME/.codex}/skills/codex-shengtu"
```

清理脚本 dry-run：

```bash
python3 scripts/cleanup_deliveries.py \
  --cwd "$PWD" \
  --retention-days 7 \
  --current-run-id test-current \
  --dry-run \
  --force
```

## 仓库结构

```text
.
├── SKILL.md
├── agents/
│   └── openai.yaml
├── references/
│   └── web-gpt-image-workflow.md
├── scripts/
│   └── cleanup_deliveries.py
├── docs/
│   └── assets/
│       ├── hero.png
│       └── sample-output.png
├── README.md
└── LICENSE
```

## 许可

MIT License.

## Disclaimer

This is an independent community skill for Codex workflows. It is not an official OpenAI product. ChatGPT, Codex, Chrome, and related product names belong to their respective owners.
