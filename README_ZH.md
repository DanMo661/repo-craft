<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/banner-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/banner-light.svg" />
  <img alt="repo-craft — 面向全球开源项目的代码校验型主页包装、明暗双主题视觉与去 AI 味审计技能" src="./assets/banner-light.svg" width="100%" />
</picture>

<h1 align="center">repo-craft</h1>

<p align="center">
  <strong>把原始代码仓库打磨成明暗自适应、代码可校验的开源项目门面。</strong>
</p>

[![Version](https://img.shields.io/badge/version-0.1.0-c2590a?style=flat-square)](SKILL.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-1a7f37?style=flat-square)](LICENSE)
[![Standard: Agent Skills](https://img.shields.io/badge/standard-Agent%20Skills-1f2328?style=flat-square)](https://agentskills.io)
[![Audit Rules](https://img.shields.io/badge/audit%20rules-54-59636e?style=flat-square)](scripts/audit_readme.py)

<p align="center">
  <a href="./README.md">English</a> · <strong>简体中文</strong>
</p>

</div>

---

很多硬核开源项目在前 10 秒就流失了访客：要么只有几行草稿、没有视觉证据，要么把 3,000 字配置表全堆进主页，要么透明底架构图在 GitHub 暗黑模式下彻底隐身，或者随手让 AI 写了一版充斥营销套话和幻觉命令的 README。

**`repo-craft`** 是一个开放标准 Agent Skill（`SKILL.md` + 可审计的本地 Python 脚本），全部结构规则与阈值来自对 [148 个真实 GitHub 仓库的实证基准研究](references/benchmark-summary.md)。它教编码 Agent 先读懂真实源码、按项目品类匹配蓝图、零 Figma 生成明暗双主题视觉资产，并在交付前跑通 54 条确定性渲染与去 AI 味硬检查。

```text
Phase 0: 静默侦察源码与现状  ──▶  Phase 1: 10 秒假设确认卡（最多 2 项带默认值的微调）
                                                     │
                                                     ▼
Phase 3: 元数据与发布清单    ◀──  Phase 2: 生成视觉图 + 证据写作 + 54 条审计 + 双主题预览
```

<div align="center">
  <img alt="repo-craft 本地审计脚本运行输出示例：54 条规则零报错通过" src="./assets/terminal-demo.svg" width="92%" />
</div>

---

## 快速开始

按开放 Agent Skills 标准安装（兼容 Claude Code、Codex、Cursor、Antigravity、OpenCode 与 DeepSeek Harness）：

```bash
# 通用一行安装
npx skills add DanMo661/repo-craft

# 或直接 clone 到本地 skills 目录
git clone https://github.com/DanMo661/repo-craft.git ~/.agents/skills/repo-craft
```

在任意目标仓库里直接用自然语言触发：

- 「帮我重构这个项目的 README，配齐明暗双主题 Banner、Social Preview 和仓库 Topics」
- 「先体检一下现有 README，先别改文件」（进入 `audit` 只读模式）
- 「把 README 和中文版去一下 AI 味，保留我原来的实机截图」（进入 `polish` 模式）
- 「用 `minimal-mono` 风格生成一套明暗 Banner 和 `1280x640` Social Preview」（进入 `assets` 模式）

也可以直接运行内置的 Python 3.10+ 脚本（无隐蔽联网行为；装有 `Pillow` 时启用 PNG 暗黑对比度像素检测，装有本机 Edge/Chrome 时启用高清 PNG 渲染）：

```bash
# 1. 对任意 README 执行 54 条 GFM、暗黑模式、SVG、断链、版面与中英反 AI 味检查
python -B scripts/audit_readme.py README.md --repo-root . --archetype ai-agent --check-social-preview assets/social-preview.png

# 2. 生成明暗双主题不透明圆角卡片 SVG Banner（5 套预设）与 1280x640 社交预览图
#    （此处输出到已 gitignore 的 preview-out/；在你的目标仓库中可改用 --out-dir assets）
python -B scripts/gen_assets.py banner --title "my-tool" --tagline "Single-binary SQL log viewer." --preset terminal-hacker --out-dir preview-out/assets
python -B scripts/gen_assets.py social --title "my-tool" --tagline "Single-binary SQL log viewer." --repo "owner/my-tool" --preset terminal-hacker --out preview-out/assets/social-preview.png

# 3. 按 GitHub HTML 过滤规则在本地预览 Light / Dark / 主题错配三套渲染图
python -B scripts/preview_render.py README.md --themes light,dark,desync --screenshot
```

---

## 数据底座：148 个真实仓库实证基准

`repo-craft` 不照搬千篇一律的 README 模板，而是基于 [132 个跨 6 大品类的全球爆款仓库](research/data/combined_148_repos.json)（`25 cli`、`25 library`、`25 ai-agent`、`25 app`、`20 plugin`、`12 hardware`，中位 `38,802` Star）与 `16` 个匿名活跃低星仓库（`5–40★`）的定量对照得出规则：

| 指标 | 爆款仓库组（n = 132） | 低曝光对照组（n = 16） | 实测差距 |
| :--- | ---: | ---: | ---: |
| 外链外部文档站或 Wiki | **94.7%** | 43.8% | **+50.9pp** |
| 在 README 内堆砌表格 | **37.9%**（中位 0 个） | 87.5%（中位 3 个） | **−49.6pp** |
| 首屏（前 45 行）存在视觉证据 | **90.2%**（App 达 `100%`） | 62.5% | **+27.7pp** |
| GitHub `About` 一句话简介长度 | **61 字符** | 135.5 字符 | **精炼 2.2 倍** |
| `<picture>` 明暗切换 vs 旧 `#gh-dark-mode-only` | **24.2%** vs 3.0% | 12.5% vs 0.0% | **8:1 压倒性采用** |
| 在 README 中嵌入 Mermaid 图表 | **0.8%**（1/132） | 0.0% | 默认不滥用 |

完整分品类数据见 [`references/benchmark-summary.md`](references/benchmark-summary.md)。

---

## 核心能力

- **6 大品类按需蓝图**：拆分为 [`cli`](references/archetypes/cli.md)、[`library`](references/archetypes/library.md)、[`ai-agent`](references/archetypes/ai-agent.md)、[`app`](references/archetypes/app.md)、[`plugin`](references/archetypes/plugin.md)、[`hardware`](references/archetypes/hardware.md)，Agent 识别仓库后只加载对应一份，避免撑爆上下文。
- **5 套防撞脸视觉预设**：[`minimal-mono`](references/visual-presets.md)、`product-studio`、`terminal-hacker`、`editorial-docs`、`craft-badge`。全部采用 GitHub Primer v8+ 配色、仅用跨平台系统字体栈，并以不透明圆角卡片容器（`rx="16"`）防止系统与 GitHub 主题错配时文字隐身。
- **54 条确定性审计引擎（`scripts/audit_readme.py`）**：自动抓出 GitHub 会剥离的 HTML（`style=`、`class=`、内联 `<svg>`）、CommonMark 空行陷阱、Windows 上容易漏掉的大小写断链、透明黑字 PNG 暗黑隐身、中英文一级套话黑名单、一边倒全勾对比表与无数据出处倍速宣称。
- **GitHub 过滤同构预览（`scripts/preview_render.py`）**：本地先按 GitHub Sanitizer 剥离禁用标签，再生成 Primer v8+ `Light`、`Dark` 与 `Desync` 错配压力测试页面及无头浏览器截图，推送前肉眼验收。
- **仓库发现与发布清单（`references/metadata-launch.md`）**：同步产出 `50–100` 字符 `About` 文案、`5–10` 个精准 `Topics`、中英双语防漂移规则以及 2 分钟 GitHub 手动收尾与 Show HN 发布清单。

---

## 与现有工具的取舍对比

| 工具 | 代码实证校验 | 视觉资产（`<picture>` + `1280×640`） | 中英反 AI 味硬门禁 | 最适合的场景 |
| :--- | :--- | :--- | :--- | :--- |
| **`repo-craft`** | 54 条确定性规则 + 源码清单核对 | 明暗 SVG Banner、终端卡片、PNG 社交图 | 正则 + 结构审计 + 改写范例 | 在编码 Agent 内完成单个开源仓库的完整门面包装 |
| **`readme.so` / `Best-README-Template`** | 无 | 手动准备 | 无 | 习惯网页拖拽拼接、不想跑本地脚本的作者 |
| **`charmbracelet/vhs`** | 无 | **真实交互式终端动图/MP4**（动态效果更强） | 无 | 录制可交互 TUI/CLI 动画（可与 `repo-craft` 配合使用） |
| **`blader/humanizer` / `stop-slop`** | 无 | 无 | **更细的英文长文文风打磨** | 润色技术博客、长文叙事或非仓库类发布稿 |

---

## 不适用场景（Non-Goals）

- **个人 GitHub Profile（`<username>/<username>`）主页**：v0.1 不覆盖，当前专注单项目仓库展示面。
- **多页完整文档站**：长篇 API 手册与教程请交给 VitePress、Docusaurus、MkDocs 或 Mintlify，`repo-craft` 只负责把根目录 README 做成精炼入口并外链文档站。
- **无图形环境自动录屏 GUI 应用**：在缺少运行中桌面/浏览器界面的无头环境下，不会编造假界面图，而是输出精确的 `2×` Retina 截图规格清单交由作者补拍。
- **静默修改远端仓库配置**：绝不擅自执行 `gh repo edit`、上传 Social Preview 或 `git push`，所有远端改动均由用户手动确认执行。

---

## 目录结构与自测

<details>
<summary>展开目录树与单元测试命令</summary>

```text
repo-craft/
├── SKILL.md                         # 核心 Agent Skill 入口（4 阶段流程、6 条硬约束）
├── references/
│   ├── benchmark-summary.md         # 148 个仓库统一实证统计
│   ├── archetypes/                  # cli / library / ai-agent / app / plugin / hardware
│   ├── visual-presets.md            # 5 套视觉预设、Primer v8+ 色值、GFM 渲染红线
│   ├── anti-slop.md                 # 中英去 AI 味词库、Non-Goals 与 10 组改写对照
│   └── metadata-launch.md           # About、Topics、双语同步与 2 分钟发布清单
├── scripts/
│   ├── audit_readme.py              # 54 条确定性 README 与视觉审计脚本
│   ├── gen_assets.py                # 明暗 SVG Banner、终端卡片与 1280x640 社交预览图
│   └── preview_render.py            # GitHub 过滤同构 Primer v8+ 三主题预览与截图
├── tests/                           # 55 组含反向用例的单元测试
├── research/                        # 148 仓原始 JSON 数据、采集脚本与 4 份深度报告
├── assets/                          # 本仓库自用 Banner、终端卡片与 social-preview.png
├── README.md                        # 英文主文档
├── README_ZH.md                     # 中文文档
└── LICENSE                          # MIT
```

运行全套自测（`55` 项测试）：

```bash
python -B -m unittest discover -s tests -v
```

</details>

---

## 许可协议

[MIT](LICENSE)

<!-- repo-craft:sync-source README.md -->
