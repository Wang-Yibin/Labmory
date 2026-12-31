# Labmory

Labmory 是一套面向研究者和 AI 助手的 Markdown 模板。它把每个课题的研究历程、实验依据和论文论点关联起来，方便在新会话中接续工作，写作时回查原始证据。

设计目标是让研究结束后的你能回答两个问题。

- **研究是怎么走到这一步的？** 按日期回看动机、原始猜想、讨论反馈、失败、转向和决定，分清当时的判断与事后解释。
- **论文里的每句话凭什么成立？** 从关键论点找到支持与反对证据、原始材料、分析方法和适用范围。允许结论被削弱或否定。

## 初始化

在本仓库根目录运行，使用 Python 3 标准库。目标应是模板库以外的独立课题根目录。

```bash
python3 scripts/init_memory.py /path/to/project --name "新课题" --dry-run
python3 scripts/init_memory.py /path/to/project --name "新课题"
python3 scripts/check_memory.py /path/to/project
```

- 默认日期为当天，可传 `--date YYYY-MM-DD`。已有 `AGENTS.md` 始终保留。请把生成的 `AGENTS.research-memory.md` 相关规则手动合入，确认后移走该副本。
- 已有记忆或同名合并稿时默认停止。**不要用 `--force` 升级已有课题**。它会先把同名文件复制到课题根下的 `.research-memory-backup-*`，再用空白模板重置这些文件。备份可能包含敏感内容，不要公开。升级时建议在临时目录初始化，对比后仅合入需要的结构和规范。
- 使用能自动读取项目 `AGENTS.md` 的客户端。其他客户端可在各自的启动说明中加入“新会话首次处理包含 Research-Memory/INDEX.md 的课题任务时，先读该课题根目录 AGENTS.md，再按其指引读取 Research-Memory/INDEX.md；同一会话内已读过不再重复读取，无关问答跳过，不要扫描其他课题。”模板不改全局设置。
- 首次只需填写[目标](template/Research-Memory/01_project/goals.md)和[当前快照](template/Research-Memory/07_progress/current_state.md)。没有相应材料的页面留空。

## 自定义协作方式

初始化后，编辑**课题目录**中的 [Research-Memory/06_collaboration/preferences.md](template/Research-Memory/06_collaboration/preferences.md)。默认跟随用户的交流语言，不预设研究领域或投稿目标。可以分别约定讨论和写作语言、回复详略及更新通知方式。

默认请助手主动记录实质进展。若需要先审阅再写入，请在首次协作前修改“记忆维护”一栏。读写依赖助手遵循项目指令，初始化脚本不会启动后台服务。自定义偏好不改变只读限制、操作权限和证据核验要求。

## 日常协作

[AGENTS.md](template/AGENTS.md) 规定读写方式，[INDEX.md](template/Research-Memory/INDEX.md) 只作目录。新会话先读索引和课题偏好，通常再选 0–3 篇相关专题，按编号检索具体段落。进入写作或审计时再查原件。不要把全部记忆粘进启动提示。

举例说明一次假说被推翻后如何记录，以下编号仅作示范。

1. 提出 HYP-001 时写下预测、适用范围和能推翻它的结果。探索性观察如实标明，保留提出者和日期。
2. EXP-003 的对照出现反例。记录执行条件、原始材料位置及版本，核实实验有效性。追加 HYP-001 修订，原预测保留。
3. 若因此改变方向，在 DEC-002 中记录选择及被放弃的替代方案，时间线只加一行链接。若论文论点 CL-001 受影响，更新证据表，收窄表述或撤回。
4. 快照只写当前可继续的工作。每项事实保留一个主记录，其他页面用相对链接加编号引用。保留原始材料并定期核查路径、版本和访问权限。

## 开始写论文

先读[时间线](template/Research-Memory/05_history/timeline.md)、[叙事主线](template/Research-Memory/09_paper/story.md)、[论点证据表](template/Research-Memory/04_experiments/evidence.md)。按写作任务回查原件。

| 写作任务 | 优先核查 |
|---|---|
| 摘要、引言、相关工作 | 动机、研究缺口、文献原文与最近工作差异 |
| 方法 | 假说演化、设计取舍、推导成立条件、实际实现 |
| 实验与图表 | 对照是否可比、筛选规则、负结果、可复现步骤 |
| 贡献、局限和答辩 | 每个论点的反证、替代解释、最强质疑和证据缺口 |

投稿前逐条检查核心论点能否回到原始材料，并从改变方向的实验正查它影响了哪些结论。找不到证据就补证、收窄或删除表述。叙事顺序可以调整，发现历史不可改写。

## 维护与验证

超长时经同意再按 [COMPACT.md](template/Research-Memory/COMPACT.md) 归档。保留原文，由专题页直链归档。索引不随实验次数增长。敏感记录及原始材料遵循所属课题的保密与备份要求。

```bash
python3 scripts/check_memory.py template
python3 -B -m unittest discover -s tests -v
```

检查器接受课题根目录或记忆目录。缺少索引或快照、普通 Markdown 相对链接断开、两跳内不可达、实例残留初始化占位符均返回非零。目录过深、行数或字符量超限、规则合并提示仅告警。检查器不核验网页、锚点、编号指向、科学真实性或归档内容完整性。字符数仅用于预警，不等同于模型 token 数。
