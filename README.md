# Rugui Agent POC · 一体化内容包 v0.3

从一张产品白底图，或一个还没有产品的节日选题开始。和 AI 助手一起确定**拍什么、怎么拍、每个渠道发什么**。可以只做一条短片，也可以准备整套商片、视频和图文。

[下载 v0.3 源码包](https://github.com/ZeuzFan/rugui-agent-poc/archive/refs/heads/codex/rugui-v0.3-content-pack.zip) · [中文指南](GUIDE.md) · [空白产品档案](templates/content-brief.json) · [验收清单](pack-review.md)

## 第一次用：选一段发给助手

解压后，用能读取本地文件的 AI 助手打开包含 `SKILL.md` 的文件夹。没有自动识别 Skill 也可以直接复制下面的指令。

**手边有一款真实客订** · 附上获准使用的白底图和可选的参考图：

```text
请读 SKILL.md。图 1 是产品白底图，图 2 只参考光线和构图。
只允许展示产品，不讲客户故事，不外传图片。优先做小红书。
先指出不能改变的产品细节，给一个主视觉方向和交付清单，等我选。
```

**只有节日选题，没有客订产品** · 不用准备图片：

```text
请读 SKILL.md。为读书日构思一款虚构的书签，不冒充真实订单。
先提出系列名、一句话故事和白底原型方向，再列出要准备的素材。
我想做一条 15 秒短片和一篇小红书笔记。先不调用外部服务。
```

第一轮先看方向和缺项。认可后可以说：**“先做一张样板，等我确认再扩图。”** 图片、视频生成或剪辑需要另有可用工具和授权；排产脚本不会自动出片、上传或发布。

## 工作流架构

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

**产品来源决定能讲什么，创作路线决定怎么拍。** 真实客订遇到节日依然是客订。未获故事授权时，只在许可范围内展示产品。普通节点可选活动模块，大节点需要负责人确认活动机制。

| 需要什么 | 助手会准备什么 |
| --- | --- |
| [商片](studio.md) | 静物、微距、上身和同一模特的不同状态；核实佩戴比例，按要求提供干净版与水印版。 |
| [视频](video-workflow.md) | 逐镜列出动作、时长、特写目标和制作方法。需要人物动作时，静图平移、推拉或提高帧率不能替代动作。 |
| [渠道图文](editorial-workflow.md) | 小红书封面与笔记、公众号长图文、朋友圈转发图；抖音和视频号分别准备标题与封面。 |
| [节点活动](campaign.md) | 规则待确认项、分阶段物料、排期建议、企微承接和复盘计划。 |

<details>
<summary>开发者：本地试跑、安装与测试</summary>

在源码包根目录运行（Python 3 标准库）。两个示例分别生成产品档案对应的排产看板、任务卡和验收模板。查看生成目录里的 `WORKBOARD.md`，再次试跑请换新目录。

```sh
python3 scripts/content_pack.py select examples/pack-catalog.json
python3 scripts/content_pack.py plan examples/pack-custom.json --out private-runs/demo-01
python3 scripts/content_pack.py plan examples/pack-event.json --out private-runs/demo-02
```

```sh
python3 install.py --agent codex --project /path/to/project
python3 -B -m unittest discover -s tests
```

安装目标还可选 `claude`、`cursor`、`copilot`、`gemini`、`windsurf`、`cline` 或 `opencode`，也可使用 `--skills-dir`。Skill ID 为 `rugui-content`，安装器不覆盖已有目录。复制测试不等于各客户端已通过原生调用验证。[WorkBuddy 进度](FEATURES.md)

</details>

**隐私与发布：** 客户原图、授权凭据和真实档案保存在私有目录。外部生成、费用、人工验收和发布分开确认。请勿把客户资料提交到公开仓库。
