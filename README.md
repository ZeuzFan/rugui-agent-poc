# Rugui Agent POC · 一体化内容包 v0.3

一份产品档案，统一商片、视频和五个渠道的图文。**先分清产品来自哪里，再决定怎么拍。** 只做单条视频也可以。

[中文使用指南](GUIDE.md) · [空白产品档案](templates/content-brief.json) · [整包验收](pack-review.md)

## 直接试用，不用写代码

用能读取项目文件的 AI 助手打开本目录，把下面一段发给它。真实照片和合同留在私有项目里。

**场景一 · 节点没有现成客订产品**

```text
请读 SKILL.md。做一个读书日品牌企划，没有客订产品。
先提系列名、情感线、一句话故事核和白底设计方向。
这是大节点，请列出整包物料和活动缺项，先不制作。
```

**场景二 · 日常有真实客订产品**

```text
请读 SKILL.md。图 1 是本款白底图，图 2 是同款侧面。
只获准展示产品，不能讲客户故事。先列不可改变的细节，
再给主视觉方向、各渠道交付清单和待确认项。不要外传。
```

## 工作流架构

```mermaid
flowchart TD
    I["内容需求"] --> D["节点无客订 · AI 设计与故事核"]
    I --> C["真实客订 · 热点匹配或轮排"]
    C --> R["逐渠道授权 · 未获准只展示产品"]
    D --> P["单品档案 · 唯一白底图与外观约束"]
    R --> P
    P --> V["A 模仿 / B 创意 · 人工确认视觉样板"]
    V --> S["商片 · 双版本"]
    V --> F["渠道视频"]
    V --> T["五渠道图文"]
    V --> M["活动 · 大节点必选"]
    S --> Q["统一验收 · 缺项退回对应模块"]
    F --> Q
    T --> Q
    M --> Q
    Q --> H["人工定稿 · 交付与复盘"]
```

**A · 模仿** 借参考的技法；**B · 创意** 从产品出发找新表达。两种业务场景都能选 A 或 B。真实产品遇节点只加活动，不改真实情感线。

## 本地试跑（可选）

源码包内运行，Python 3 标准库即可。使用包不含源码示例和安装器，可直接加载 `SKILL.md`。

```sh
python3 scripts/content_pack.py select examples/pack-catalog.json
python3 scripts/content_pack.py plan examples/pack-custom.json --out private-runs/demo-01
python3 scripts/content_pack.py plan examples/pack-event.json --out private-runs/demo-02
```

先看每个目录的 `WORKBOARD.md`。任务卡与验收单是计划，不是成片；不会自动上传、发消息或发布。出图和剪辑需要另有工具及授权。

<details>
<summary>安装到常用项目与运行测试</summary>

```sh
python3 install.py --agent codex --project "/path/to/project"
python3 -B -m unittest discover -s tests
```

`codex` 可换成 `claude`、`cursor`、`copilot`、`gemini`、`windsurf`、`cline` 或 `opencode`。也可使用 `--skills-dir` 指定目录。稳定 ID 仍为 `rugui-content`，安装不覆盖旧版，请用干净项目试用。文件复制测试不代表各客户端都已实测。[WorkBuddy 适配进度](FEATURES.md)

</details>
