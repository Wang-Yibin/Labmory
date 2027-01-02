# Reconstructing an ongoing project

Recover how the research evolved and where to verify it. Follow the project's preferences. In read-only mode, report findings and questions without writing. Respect installation-only requests.

## 1. Preserve context before it disappears

- Extract motivations, predictions, disagreements, discarded ideas, decisions and turning points from visible project conversations. Separate who proposed, approved and carried out each action. Keep reasons absent from files.
- Sketch a tentative timeline. Label handoff summaries as secondhand. Never claim access to unseen conversations. Check existing IDs to avoid duplicates.
- Confirm today's question and working version. Distinguish the start of research, creation of the repository and installation of Labmory. Connect earlier names and phases.

## 2. Check sources in both directions

Before reconstruction, use `python3 Labmory/query_memory.py tree` as needed, then `get experiments`, `get G01` or `search keyword` to avoid duplicating entries. Confirm groups, protocols, run IDs and source path rules. After recording, sample `get EXP-098` and `links EXP-098 --reverse` with real IDs and verify against originals. If unavailable or empty, inspect the Markdown directly and flag gaps.

Use only authorized project material. Scan headings, version summaries and study lists first. Search by key date, alias, version or run ID. Cover phases before details. Avoid switching branches, restoring deleted files, running studies or reading unrelated personal material.

| Source | What to look for |
|---|---|
| Plans, notebooks, annotations, meeting records | Early questions, objections and alternative explanations |
| Version history, unmerged work, reversions, reviews | Abandoned attempts and tradeoffs. Removed code alone does not establish failure |
| Run lists, configurations, logs, analyses and outputs | Match versions, data, controls and metrics. Look for anomalies, repetitions, interruptions, invalid runs and negative results |
| Drafts, figures, generation scripts and presentations | Trace numbers back to sources and results forward to decisions. Distinguish repeated reporting from independent replication |

Preserve conflicting sources. Later accounts alone cannot establish earlier predictions. File modification dates may differ from event dates.

## 3. Prompt recall with specific clues

Show a short timeline and its uncertainties. Investigate what you can first. Ask one to three high-value questions per round, prioritizing gaps that affect claims, next steps or irreplaceable history.

- “The plan focused on A, but the next experiments explored B. What happened between them? Do you recall a discussion or observation that changed your mind?”
- “These reports disagree. Which one informed the decision? Do you remember the run name or where to look?”
- “Did a whiteboard discussion or early draft shape the final approach? Which attempts left no code?”

Avoid suggesting answers. Follow up on leads, verify and report your revised understanding. Allow uncertainty, skipping or deferral. Continue independent work without asking repeatedly.

## 4. Record and hand off

- For verified reconstructions consult Labmory first. Retain older notes as sources for gaps, conflicts or provenance checks.
- Distinguish a hypothesis’s recalled origin, earliest documented appearance with source, and reconstruction date. The earliest record only shows the idea existed by then. Leave unknown dates open.

- Separate event and recording dates. Cite sources. Label individual statements as verified, recalled by the researcher, inferred or unknown. The result may be verified while the motivation is recalled. Keep earlier views and reasons for corrections.
- Use the [index](../INDEX.md) to file details. Give each turning point one [timeline](timeline.md) row linked to the relevant hypothesis, decision, study or negative result. Update [evidence](../04_experiments/evidence.md) including counterexamples. Avoid copying sensitive material, transcripts or long logs.
- Refresh the [snapshot](../07_progress/current_state.md). Put conflicts and unchecked sources in [open questions](../07_progress/open_questions.md) with the next place to look. Resume from gaps.
- Trace one key claim to its source and one turning point to contemporary evidence. Report coverage, gaps and leads. Stop when no promising leads remain. Passing structural checks cannot establish completeness.
