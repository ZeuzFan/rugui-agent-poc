# Rugui Agent POC

给 AI 助手一张产品白底图，或一个节日选题，先确定视觉方向，再按需准备商片、视频分镜和五渠道图文。

**试用一体化内容包，请打开 [v0.3 分支](https://github.com/ZeuzFan/rugui-agent-poc/tree/codex/rugui-v0.3-content-pack) 或 [直接下载 v0.3 ZIP](https://github.com/ZeuzFan/rugui-agent-poc/archive/refs/heads/codex/rugui-v0.3-content-pack.zip)。** 当前 `main` 保留早期单条视频框架，直接下载 `main` 不包含新版整包工具。

[中文使用指南](https://github.com/ZeuzFan/rugui-agent-poc/blob/codex/rugui-v0.3-content-pack/GUIDE.md) · [交付与验收](https://github.com/ZeuzFan/rugui-agent-poc/blob/codex/rugui-v0.3-content-pack/pack-review.md) · [当前适配进度](https://github.com/ZeuzFan/rugui-agent-poc/blob/codex/rugui-v0.3-content-pack/FEATURES.md)

## 试一次，不用写代码

解压 **v0.3**，用能读取文件的 AI 助手打开含 `SKILL.md` 的目录，附上有权使用的产品图，复制这段话：

```text
请读 SKILL.md，图 1 是产品白底图。只允许展示产品，不讲客户故事。
先告诉我哪些细节不能改变，再给一个主视觉方向、15 秒视频分镜
和一篇小红书笔记的配图顺序。先不上传图片或调用付费服务。
```

没有现成产品？试试「为读书日构思一款虚构的书签，先给系列名、故事和白底原型方向」。有参考就借拍法，没参考就从产品出发做原创。

## v0.3 工作流架构

```mermaid
flowchart TD
    D["节点选题 · 暂无客订"] --> F["拟定系列、故事与白底原型"]
    C["真实客订 · 已有产品"] --> R["核对实物、真实关系与渠道授权"]
    F --> P["单品档案 · 确认唯一白底基准"]
    R --> P
    P --> A["A · 模仿参考拍法"]
    P --> B["B · 从产品出发做原创"]
    A --> V["人工确认方向与视觉样板"]
    B --> V
    V --> S["商片与佩戴图"]
    V --> M["视频分镜与制作"]
    V --> T["五渠道图文"]
    V -.-> E["节点活动"]
    S --> Q["核对产品、授权与成品表现"]
    M --> Q
    T --> Q
    E --> Q
    Q -->|通过| H["人工定稿与交付"]
    Q -->|需返修| X["只重做受影响的物料"]
    X --> Q
    classDef focus fill:#17483f,color:#ffffff,stroke:#17483f
    classDef source fill:#f3eee4,color:#473929,stroke:#bca380
    classDef review fill:#e5f1ed,color:#153f36,stroke:#6a998b
    class P,V,H focus
    class D,C source
    class Q,X review
```

**五渠道：** 小红书、公众号、朋友圈、抖音、视频号。各渠道分别核对故事授权。普通节点可选活动，大节点需要确认活动机制。

Skill 负责组织工作与验收。实际生图、剪辑和图生视频需要相应工具及授权。静图推拉不等于人物动作，技术检查通过也不等于可以发布。

<details>
<summary>维护旧项目：main 分支的单条视频框架与安装说明</summary>

当前目录以 [SKILL.md](SKILL.md) 为入口，处理约 15 秒的品牌视觉与产品特写。从[品牌规范](brand-profile.md)、[单条需求](video-brief.md)到[视频流程](video-workflow.md)和[成片验收](video-review.md)，均可按实际需求调整。当前分支没有内置渲染后端。

```sh
python3 install.py --agent codex --project /path/to/project
# 自定义位置时改用以下命令，二选一
python3 install.py --skills-dir /path/to/project/custom-skills
```

| 目标助手 | 项目目录 | 验证状态 |
| --- | --- | --- |
| Codex | `.agents/skills/rugui-content/` | 已验证复制，未验证自动发现 |
| Claude Code | `.claude/skills/rugui-content/` | 已验证复制，未验证自动发现 |
| Cursor | `.cursor/skills/rugui-content/` | 已验证复制，未验证自动发现 |
| GitHub Copilot | `.github/skills/rugui-content/` | 已验证复制，未验证自动发现 |
| Gemini CLI | `.gemini/skills/rugui-content/` | 已验证复制，未验证自动发现 |
| Windsurf | `.windsurf/skills/rugui-content/` | 已验证复制，未验证自动发现 |
| Cline | `.cline/skills/rugui-content/` | 已验证复制，未验证自动发现 |
| OpenCode | `.opencode/skills/rugui-content/` | 已验证复制，未验证自动发现 |


安装目标：`codex`、`claude`、`cursor`、`copilot`、`gemini`、`windsurf`、`cline`、`opencode`。目录名为 `rugui-content`。安装器不覆盖已有文件；只安装到需要的目录。没有 Python 时可手动复制 [安装脚本](install.py) 列出的技能文件。没有自动发现时，让助手直接阅读 `SKILL.md`。

[AGENTS.md](AGENTS.md)、[CLAUDE.md](CLAUDE.md) 与 [GEMINI.md](GEMINI.md) 提供入口。验证原生兼容性还需在对应客户端中实际调用、核对文件加载，并确认缺少工具时不会误报成片或擅自发布。

</details>

请把客户照片、已填写的档案、合同、凭据和未发布作品留在私有目录，不要提交到公开仓库。
