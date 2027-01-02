# Archiving research records

Proceed only with explicit approval. Skip this guide during routine work.

1. **Back up.** Check versions and pending edits. Stop without a recoverable copy. Project Git ignores Labmory by default. Inventory IDs, run IDs, counts, source paths, references and known gaps before moving anything. Preserve important snapshot changes.
2. **Move complete entries** from finished phases into `archive_topic_phase.md` in the same directory. Keep dates, authors, predictions, reasoning, revisions and counterexamples. Preserve table headers, units, groups, versions, protocols, budgets, run IDs, validity and limits. Back up primary data separately.
3. **Preserve path resolution.** Copy each table's original rule, e.g. `[Root](../../runs/)` and `{run}/result.txt` on one line immediately above the table under the same heading with no intervening table. Keep column names and values. For partial moves retain the rule and header on both pages.
4. **Keep a route back.** Leave one bullet per batch on the owning page with a relative link, phase, dates, ID range, count, keywords, aliases and scope. Avoid tables for this list so it stays out of exports. Update references and group summaries. Keep ordinary notes within two hops of INDEX. Groups may nest through child links. Link each `archive_*.md` directly from its owner in the same directory. Keep files flat and individual archives off the main index.
5. **Reconcile.** Compare the original with active and archived rows combined. Check counts, ID and run pairs, text, resolved paths, references and counterexamples. Distinguish retries from duplicates. Test an old ID and a partial clue. Trace a claim back to the source and an old experiment forward to a decision. Substitute real IDs below or inspect the Markdown directly if the tool is unavailable.

```sh
python3 Labmory/query_memory.py get EXP-098
python3 Labmory/query_memory.py links EXP-098 --reverse
python3 Labmory/query_memory.py links CL-001
python3 Labmory/query_memory.py search keyword
```

6. **Report.** The template repository's `scripts/check_memory.py <project> --check-evidence` can check declared paths for existence. It cannot detect a wholly omitted rule or prove completeness. Stop and restore affected originals if records were lost or paths misdirected. List unavailable sources separately and report only the scope verified.
