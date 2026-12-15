# Rugui Agent POC

用一张产品图，和 AI 助手一起设计一条**约 15 秒的品牌短片**：怎么开场、镜头推近哪个细节、最后让人记住什么。

[下载 v0.2 源码包](https://github.com/ZeuzFan/rugui-agent-poc/archive/refs/heads/codex/rugui-v0.2.zip) · [查看分镜示例](examples/selected-concept.json) · [成片验收清单](video-review.md)

## 第一次用，不用安装

1. 解压源码包，用能读文件和图片的 AI 助手打开包含 [SKILL.md](SKILL.md) 的文件夹。
2. 在对话里附上你有权使用的产品照，选下面一段发送。不要把私有素材提交到公开仓库。

**只有产品照？走 B · 创意路线。**

```text
请读取 SKILL.md。图 1 是我的产品照，请给我 3 种不同的 15 秒短片拍法。
每种写清开场、推近哪个细节、为什么。推荐最适合现有素材的一种，等我选。
```

**有想借鉴的拍法？再附一张参考图，走 A · 模仿路线。**

```text
请读取 SKILL.md。图 1 是我的产品，图 2 仅供分析。
借鉴图 2 的侧光和留白，为图 1 设计一条 15 秒短片。先给拍法和补拍清单，不要出片。
```

**选好后继续说：**“我选 B2。请把 15 秒拆成分镜，逐镜标出起止时间、素材、推近目标和缺少的镜头。”把 `B2` 换成你选的方案编号。

## 工作流架构

```mermaid
flowchart TD
    I["素材与品牌要求"] --> A["A · 模仿：拆解参考拍法"]
    I --> B["B · 创意：提出不同故事"]
    A --> S["你选方向，助手写分镜"]
    B --> S
    S -->|素材、工具和授权齐备| V["剪辑或生成视频"]
    S -->|条件不足| H["交付分镜和缺项清单"]
    V --> Q["验收产品细节、运镜和规格"]
    Q -->|需要返修| V
    Q -->|通过| D["交付成片，等你定稿"]
```

Skill 不自带视频生成或剪辑工具。选定方案不代表允许上传素材、付费或发布。

<details>
<summary>可选：把 Skill 安装到常用项目</summary>

在源码目录运行，替换项目路径。安装器不会覆盖已有的 `rugui-content` 目录。

```sh
python3 install.py --agent codex --project "/path/to/project"
```

`codex` 可换成 `claude`、`cursor`、`copilot`、`gemini`、`windsurf`、`cline` 或 `opencode`。已验证文件复制，未逐一验证客户端自动加载。若未识别，请指定安装目录中的 `SKILL.md`。[WorkBuddy 适配进度](FEATURES.md)

</details>
