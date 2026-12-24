# Open Tutor · 自适应教学 Skill

[English](README.md) · [Skill 入口](.agents/skills/open-tutor/SKILL.md) · [流程设计指南](.agents/skills/open-tutor/references/design.md) · [本地记录协议](.agents/skills/open-tutor/references/journal.md)

给出你希望学会做的事，导师就能设计学习路线。也可以自己指定开场、活动顺序、何时给反馈和是否考核。通用版不预设学科、履历或固定课表。

## 直接使用

在能读取本地文件的 Agent 中打开仓库，发送一句话。

> 我想练习写展览说明，每次有 20 分钟。先讨论一个例子，再让我自己改写。今天不要考试，请保存进度。

也可以只设计方案。

> 我想学会根据地图选择步行路线。帮我设计一套工作流，包含观察、比较和独立选择。先给我看方案，暂不开课，也不保存。

如果客户端没自动识别，可以让它读取仓库根目录的 AGENTS.md。也可以把 [.agents/skills/open-tutor](.agents/skills/open-tutor) 整个目录放进客户端支持的 Skill 位置。没有文件权限时，导师可以给出交接摘要，但不能声称已经存档。

## 哪些地方可以调整

导师先确定要观察的能力，再从目标反推前置依赖和练习。每次只让学员完成一个关键动作，根据实际结果决定示范、补充练习、迁移还是结束。你可以更换教学步骤并保留历史记录。

| 设置 | 含义 |
|---|---|
| kind | 解释概念、执行操作、判断取舍、创作成果 |
| experience | 未知、初学、熟悉或经验丰富 |
| opening | 对话、示范、预测、无评分摸底或先试做 |
| steps | 自定义活动顺序，保留开场和实践 |
| verification | off 不安排考试，optional 可选独立验证，required 要求独立证据 |
| review_days | 独立通过后的复查间隔。默认关闭，仅在调用工具时检查 |

学前摸底不会被记录成正式失败。指导练习和独立通过分别记录。关闭正式考核时，可依据练习进展继续，不虚构已经验证的能力。

## 可选的本地工具

需要带 SQLite 的 Python 3.10 或以上版本。工具本身不联网、不依赖额外软件包。以下命令从仓库根目录运行。

```sh
python tutor.py preview --file examples/maps.json
python tutor.py preview --file examples/editing.json
```

以上只预览。以下用虚构示例新建一个名为 demo 的本地档案。

```sh
python tutor.py apply demo --file examples/start-maps.json
python tutor.py today demo
```

新对话可以在同一工作区继续 demo。教师负责设计具体问题、判断解释是否成立。程序负责验证流程、记录证据和检查前置条件。它无法观察未登记的帮助。

**隐私提醒**　默认数据目录为 .tutor，记录与导出文件未经加密。实际使用建议通过 --store 指定独立私有目录，避免误提交到共享仓库。Agent 所用的模型服务可能处理你发送的内容。请勿提交真实作答、私人资料或凭据。

换设备时，用 `python tutor.py export demo --to private.json` 导出私有记录。通过可信方式迁移，在新环境运行 `python tutor.py import demo --file private.json`，再用 today 核对。只能导入空档案，不能覆盖已有学习记录。

开发测试请运行 `python -m unittest discover -s tests -v`。开源许可见 [MIT](LICENSE)。
