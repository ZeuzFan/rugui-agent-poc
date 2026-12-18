# 主控工作流｜一份档案，多个交付模块

## 操作顺序

1. 先说明业务来源、用户要的模块和承诺的数量。读[产品与授权](product-source.md)，生成一份单品档案。按新的实际授权重算任务，别从旧片、合同模板或“今后都会签”推断。无来源先内部选片。
2. 看当前[品牌档案](brand-profile.md)，用[创意分流](creative-router.md)。A 有指定参考就拆出能迁移的技法；B 没有对照也能从产品出发。先选择本轮方向，再用一张样板核外观和气质；记录反馈，未通过不批量扩图。方向 ID 不是已通过的样板 ID。
3. 选定样板后，[商片](studio.md)、[视频](video-workflow.md)、[渠道图文](editorial-workflow.md)、[节点活动](campaign.md)共用该版产品和视觉约束。文字大纲可先行；需要图片的封面和成片引用通过的底片编号。只阻断缺条件的模块。扩展形式可以增加，不把约 15 秒、三张图或某一平台变成品牌规范。
4. 交[一体验收](pack-review.md)，先查硬伤再请人看。退回不合格模块，修订上游样板则复核受影响的下游。对外发送、上传飞书、发提醒、发布均是独立动作，不由此流程自动执行。

## 可移交的输入

不依赖特定助手。纯文字也能按此约定工作。需要可复查的文件时，把 [空白档案](templates/content-brief.json) 复制到私有项目。每个产品、每次修订各一份；ID 使用字母、数字、点、横线或下划线，不填文件路径。客户故事、授权书、照片与真实路径留在私有库，任务卡只放必要事实和代号。目录示例与 CLI 使用见下文。

| 字段 | 如何填 |
|---|---|
| `run_id` / `revision` | 本次生产单及修订号。换主图、创意、渠道或权限都要升版；不可复用已过时的确认。 |
| `source` / `event` | `fictional` 必有节点；`custom` 可以同时有节点；`unconfirmed` 只作保守预检，不是第三种生产场景。日常 `event: null`。 |
| `route` / `reference_id` | A 为 `reference-led`，参考须单独编号；B 为 `concept-led`，参考只能限制指定技法。这里按整包主方向记录。 |
| `product` | `id`、`label`、唯一 `white_id`、`view_ids`、不可变的 `locks`、尺寸依据 `scale_ref`。虚构另需 `series`、`emotion`、`story_core`；真实情感不明保持空。 |
| `brand_revision` / `visual_notes` | 确认过的品牌版本编号和本次视觉要点；未定稿时只记本次试验，不把建议升级为品牌规则。 |
| `visual_id` / `model_id` / `watermark_id` / `logo_id` | 已有样板、模特、批准的水印模板、原版标识的编号。出镜必须有标识时设 `logo_required: true`。无模板只阻断水印版。 |
| `quantities` / `channels` | 默认静物、微距、特写、上身局部各 1，模特 2 个不同状态，视频 1，小红书内页 3。可按单调整。默认渠道见模板，`[]` 只排商片。活动自动叠加；份数不代表必须新拍同样数量的原图。 |
| `video_targets` | 视频任务按渠道适配。先确认画幅、导出规格，再登记每条片子的唯一版本代号，如 `["douyin-9x16-v1"]`。数量与 `quantities.video` 一致；未确认时仅列计划。 |
| `clearances` | 分别记录许可和样板决定，见[授权规则](product-source.md)。产品档案不接受任意客户原文或授权条款字段。任何可读文字都须人工脱敏。 |

## 本地排产

在含 `scripts/` 的目录运行。路径是示意，用私有目录替换；不要把真实项目放进公共仓库。

```sh
python3 scripts/content_pack.py plan /private-project/brief.json --out /private-project/r1
python3 scripts/content_pack.py check /private-project/brief.json /private-project/r1/review.json
```

`plan` 不带 `--out` 时仅打印 JSON；指定未使用过的新目录，生成 `WORKBOARD.md`、`plan.json`、`tasks/*.json`、`review-template.json`。计划存在阻断项也可成功生成；这不是生产授权。`check` 退出码 0 表示记录齐备，1 表示待复核，2 表示输入无效或读写失败。不发送或运行任务卡。

## 助手间交接

一个助手可顺序扮演各角色；将任务交给外部助手须另获许可。只交相应 `tasks/<模块>.json`、对应指引和经批准的最少素材。`context` 含版本和输入摘要；`depends_on` 是前置步骤，`outputs` 是逐项交付编号。收件方只能返回本任务草稿、来源、风险与建议，不得替主控改决策。视频复核用[只读交接](review-handoff.md)。**上游的整份 plan、验收单、聊天记录、客户原文及凭据不可打包群发。**
