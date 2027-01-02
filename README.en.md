# Labmory

[简体中文](README.md) | English

**A lightweight research memory framework for researchers and AI assistants.**

> Preserve the journey. Connect the evidence. Advance the research.

## Start here

Open your research project in an AI assistant that can edit files. Give it the [Labmory repository](https://github.com/Wang-Yibin/Labmory) and tell it what you want. For example:

> Can you set up https://github.com/Wang-Yibin/Labmory for this study?

If you have already discussed Labmory, “Let’s use it here” can be enough. Use your own words. Your explicit language choice comes first. Otherwise, a request in Chinese selects Simplified Chinese. All other requests default to English.

**What you get.** The assistant sets up one language in your project. Research notes stay local by default. The assistant maintains them during collaboration. No background process watches your files.

```text
my-project/
├── AGENTS.md          Instructions for your assistant
└── Labmory/
    ├── INDEX.md       Start here to find a record
    └── ...            Goals, studies, decisions and paper evidence
```

**How to check.** Ask the assistant to show the project path, selected language and check result. If you already had project instructions, verify that they were preserved and now point to the index.

[Existing study](#joining-an-ongoing-project) · [Manual setup](#manual-installation) · [Agent instructions](#installation-guide-for-ai-agents)

## What Labmory helps you do

Labmory keeps a project's research history in linked Markdown files. It connects questions and hypotheses to derivations, experiments, source materials and paper claims. It also preserves failed attempts, disagreements and the reasons a team changed course.

- **Resume across sessions and assistants.** Give a new assistant access to the same project files. It can look up relevant decisions and open questions without loading an entire conversation.
- **Trace claims back to evidence.** Check what a result actually supports, where it fails and what a reviewer could reasonably challenge.
- **Recover earlier work.** Use existing notes, visible discussions and results to find turning points. Targeted questions help recover forgotten context while keeping recollections distinct from verified facts.

Choose the records that fit your field. A mathematician might record a proof and its counterexamples. A historian might compare sources. A qualitative researcher might document coding decisions and competing interpretations. Store only authorized references to sensitive material.

## Joining an ongoing project

The installer prepares files. An assistant with access to the project performs reconstruction. Use the current conversation before context is lost. If already initialized, skip installation.

> Read the project's AGENTS.md and [reconstruction guide](template/en/Labmory/05_history/reconstruction.md). Extract motivations and disagreements from our visible conversation. Check existing records, show me a short timeline and ask about the most important gaps. Follow up on my answers. Record what is supported, what remains uncertain and where to resume.

Provide excerpts or authorized locations for discussions the assistant cannot see.

## Privacy and backups

The installer preserves existing `.gitignore` contents and adds the following rules when needed. Add them yourself for manual installations.

```gitignore
/Labmory/
/.labmory-backup-*/
```

Review project instructions for sensitive details before committing them. Ignore rules do not untrack files or erase history. Back up private records separately. A clone of the project will lack locally ignored notes.

## Everyday collaboration

[Project instructions](template/en/AGENTS.md) guide the assistant. Read the [index](template/en/Labmory/INDEX.md) and [preferences](template/en/Labmory/06_collaboration/preferences.md) together, then consult the topics relevant to the task. Search by ID, heading or keyword. If evidence is missing, broaden the search and check original sources.

**Finding past work.** Start with [one study table](template/en/Labmory/04_experiments/experiments.md). As needed, agree on groups by stage or question and nest them through Markdown links. Track the last, best comparable and adopted results separately per group. Search archives directly by ID or narrow down by keyword. For current results, check the relevant sources only. No background process scans runs or updates records.

There is no background monitor or initial questionnaire. The assistant should update substantive progress and briefly report changes. Request review before writing if preferred. Clarify lasting preferences explicitly or confirm a recurring need when asked. Keep current settings only. Preferences never grant permissions or weaken evidence standards.

For example, record a prediction as HYP-001 before testing. If EXP-003 contradicts it, verify the study, preserve the prediction and append a dated revision. Link any change of direction to DEC-002. Narrow or withdraw CL-001 if affected. Maintain each fact in one place.

## Query on demand

Initialization installs the [query script](scripts/query_memory.py). Existing projects can copy it into `Labmory/` without reinitializing. Ask your assistant as usual. It reads local Markdown without a database or background service. Read the originals directly if Python is unavailable or notes use other formats.

```bash
python3 Labmory/query_memory.py tree
python3 Labmory/query_memory.py get experiments
python3 Labmory/query_memory.py get G01
python3 Labmory/query_memory.py get EXP-026
python3 Labmory/query_memory.py search "gradient" "depth" --scope experiments
python3 Labmory/query_memory.py group G01 --limit 10 --offset 0 --format csv
python3 Labmory/query_memory.py links CL-001
python3 Labmory/query_memory.py links EXP-026 --reverse
```

`get experiments` returns the overview before the first table. Find IDs in heading sections, rows and mentions. Write each ID in full, e.g. `CL-001, CL-002`. Bare numbers cannot be traced back. Read Markdown directly for full topics. Group IDs are case-insensitive. For non-ID text, `get` announces a fallback to search. Unmatched valid IDs stay empty. Pass separate search terms to match them on one line. `--scope` matches part of a relative path. Follow pagination hints (10 items by default, 30 for `tree` and `group`, CSV metadata on stderr). Group reads ordinary pipe tables on one page only. Use `group experiments` for ungrouped work. Mentions do not imply support. For [shared paths](template/en/Labmory/04_experiments/experiments.md), put the root link and backtick pattern on one line with exact column names in braces. Paths are hints only. The tool does not read evidence files. Check originals before assuming a record is absent.

`group` exports the current page only. For all-time rankings, CSV summaries or paper statistics, follow the group inventory to child groups and archives. Combine by EXP and run ID, reconcile counts and retries, and report gaps before claiming full coverage.

Structured queries skip fenced blocks and HTML comments. ID and link matching also skips inline code. Plain `search` still scans the original text. Bold and linked IDs work. Keep real citations outside code examples.

- Give each table its own evidence rule under the same heading, after any preceding table. Ambiguous rules produce a warning instead of guessed paths.
- `group` skips the template’s child navigation table. For mismatched column counts text mode warns, while CSV exits nonzero without a partial export. Use standard pipe tables and escape literal pipes in cells.

## Writing a paper

Start with the [timeline](template/en/Labmory/05_history/timeline.md), [outline](template/en/Labmory/09_paper/story.md) and [claim table](template/en/Labmory/04_experiments/evidence.md).

| Task | Check |
|---|---|
| Introduction and related work | Motivation, closest sources and precise gap |
| Methods | Assumptions, alternatives and actual implementation |
| Results and figures | Comparable conditions, selection, uncertainty and reproducibility |
| Contributions and rebuttal | Counterevidence, limitations and missing checks |

Before submission trace each central claim back to primary sources. Follow pivotal results forward to the decisions they changed. Preserve discovery order even if the paper tells the story differently.

## Maintenance

[Archive with consent](template/en/Labmory/COMPACT.md). Keep original entries and link archives from topics. The checker accepts a project root or its memory directory. It flags missing index or snapshot, broken relative links, ordinary notes beyond two hops and unexpanded placeholders. Depth, pending merges and size limits trigger warnings. The language marker in Labmory/INDEX.md sets character warnings for AGENTS.md and preferences.md. English uses 3,500 and 1,000 characters respectively, Chinese 2,500 and 600. Both use 50 and 30 lines. The checker cannot verify web pages, anchors, scientific truth or archival completeness.

Experiment indexes and group pages warn above 300 lines or 30,000 characters. The checker allows deeper group trees and directly linked group archives. It flags mismatched child links, missing or multiple parents and cycles. Verify grouping, freshness and comparability against the sources.

The checker uses the query parser for the experiment index, groups and experiment archives. Mismatched pipe-table row widths fail. Ambiguous rules, missing fields, missing query helpers and uncertain default privacy rules trigger warnings. Run `python3 scripts/check_memory.py <project> --check-evidence` to also check derived paths for existence. Offline or missing targets trigger warnings only. Default checks still validate explicit relative links without crawling run directories. They cannot certify that Git has never tracked private notes.

```bash
python3 scripts/check_memory.py template/en
python3 scripts/check_memory.py template/zh
python3 -B -m unittest discover -s tests -v
```
## Installation guide for AI agents

Use the conversation to identify the requested setup and target project. Ask only if missing information would change the action.

1. **Identify the project and language.** Use the specified directory or the project root established in context. Honor an explicit memory language. If the requested language is unavailable, explain the options and ask which to use. When unspecified, pass `--lang zh` for deployment requests written in Chinese and `--lang en` for all others. Ignore the language of quoted text, the README and the server locale.
2. **Initialize.** Obtain or reuse a Labmory checkout outside the project. From that checkout run `python3 scripts/init_memory.py "<project-root>" --lang en`, substituting the language selected above. Cloning alone leaves the project uninitialized. If `Labmory/` already exists, inspect it and skip reinitialization. Avoid `--force`.
3. **Preserve local instructions.** If a merge draft is generated, integrate compatible rules into the project's existing `AGENTS.md`. Ask about substantive conflicts. Remove the newly generated draft only after verifying the merge. Check the Git ignore rules in the privacy section.
4. **Start collaborating.** Read the project instructions and index in this session. Use defaults for new studies without a questionnaire. For ongoing work, follow the reconstruction guidance above. Skip research discovery for installation-only requests.
5. **Verify and report.** Run `python3 scripts/check_memory.py "<project-root>"`. Verify the installed language, entry points and check results. Report the path, language, completed scope and unresolved issues.

## Manual installation

Run from this repository with Python 3.9+ and the standard library. Choose a project directory outside this repository.

```bash
python3 scripts/init_memory.py /path/to/project --name "My study" --lang en --dry-run
python3 scripts/init_memory.py /path/to/project --name "My study" --lang en
python3 scripts/check_memory.py /path/to/project
```

For manual setup, use `--lang zh` for Simplified Chinese or `--lang en` for English. The script cannot read conversations. It defaults to English when the flag is omitted, regardless of system locale.

The installer creates `AGENTS.md` and `Labmory/` at the project root. Use `--date YYYY-MM-DD` to override today's date.

- Existing `AGENTS.md` files are preserved. Review and merge the generated `AGENTS.labmory.md`, then remove the draft.
- Existing memory or a conflicting draft stops initialization by default. **Do not use `--force` to upgrade or translate a project.** It backs up matching files under `.labmory-backup-*` and replaces them with blank templates. Compare against a fresh temporary project instead.
- If the client does not load project instructions automatically, ask it to read the project's `AGENTS.md` and follow `Labmory/INDEX.md`. Labmory does not change global settings.
- For a new study, start with [goals](template/en/Labmory/01_project/goals.md) and the [snapshot](template/en/Labmory/07_progress/current_state.md). Leave other pages blank until useful.
