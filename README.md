# Research-Memory-Template

面向科研课题的跨会话、跨 AI Agent 按需记忆母版仓库。

## 核心设计

- **课题彻底隔离**：本仓库仅作为干净母版；每开一个新课题，通过 `scripts/init_memory.py` 拷贝一份独立的 `AGENTS.md` + `Research-Memory/` 到新课题目录中，不同课题互不串记忆。
- **低 Token 四级漏斗**：精简 `AGENTS.md`（~35 行） → 路由表 `INDEX.md`（≤60 行） → 文档顶部汇总表 → 按 `[DEC-xxx]` / `[DE-xxx]` 关键词按需读单条。
- **试错可追溯**：`05_history/dead_ends.md` 用 4 要素（尝试内容 / 现象与证据 / 失效前提 / 重审条件）记录所有试错与负结果，提新方案前先查重，避免反复踩坑。
- **严格 2 级无损压缩**：`Research-Memory/COMPACT.md` 平时 0 token 不读取；仅在超红线或用户要求时按阶段/概念群横向折叠到同目录 `archive_*.md`，主文件留 1–2 行指针，长期课题上下文开销保持常数级。

## 快速上手

### 1. 为新课题初始化独立记忆

```bash
python3 /home/wangyibin/Research-Memory-Template/scripts/init_memory.py \
  /path/to/your-new-project \
  --name "你的课题名称"
```

- 支持 `--dry-run` 预演，不写入文件。
- 若目标项目已存在 `AGENTS.md`，默认不会覆盖，而是生成 `AGENTS.research-memory.md` 供手动合并（加 `--force` 可强制覆盖）。

### 2. 日常体检（断链 / 孤儿文档 / 行数红线 / 2 级深度）

```bash
python3 /home/wangyibin/Research-Memory-Template/scripts/check_memory.py /path/to/your-new-project
```

### 3. 本机多 AI Agent 一次性全局配置（可选，推荐）

为了不在每个课题目录里重复放 `CLAUDE.md`、`GEMINI.md`，可在本机全局配置（如 `~/.claude/CLAUDE.md`、`~/.gemini/GEMINI.md`）中**一次性加入以下 2 行**：

```markdown
- 新会话首次处理包含 `Research-Memory/INDEX.md` 的项目科研任务时，先读该项目的 `AGENTS.md` 与 `Research-Memory/INDEX.md`。
- 同一会话内已读过不再重复读取；无 `Research-Memory/` 的目录或与课题无关的纯工具问答直接跳过。
```

## 模板结构

```text
template/
├── AGENTS.md                        # 精简读写协议（唯一项目入口）
└── Research-Memory/
    ├── INDEX.md                     # 热层：触发条件 + 关键词路由表（≤60 行）
    ├── COMPACT.md                   # 按需无损折叠协议（严格 2 级，平时不读）
    ├── 01_project/goals.md          # 课题目标、论文命题与证伪边界
    ├── 02_decisions/decisions.md    # [DEC-xxx] 已拍板决策与重审条件
    ├── 03_insights/hypotheses.md    # 科研假说、反例与适用边界
    ├── 04_experiments/experiments.md# 实验总表与证据指针
    ├── 05_history/dead_ends.md      # [DE-xxx] 试错与负结果 4 要素台账
    ├── 06_collaboration/
    │   ├── preferences.md           # 研究者通用协作偏好
    │   └── lessons.md               # 本课题工程与协作教训
    └── 07_progress/
        ├── current_state.md         # 热层：最新快照（≤30 行）
        └── open_questions.md        # 待决问题清单
```
