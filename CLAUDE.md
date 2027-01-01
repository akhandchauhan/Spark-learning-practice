# Spark Learning Practice

Interview-prep practice for the "Ultimate Guide To Apache Spark Performance Tuning" playlist, done as LeetCode-style problems. Runs in GitHub Codespaces on a standalone cluster (1 driver + 2 executors, 1 core and 1g each). The user edits and runs notebooks in the local VS Code, with the kernel on the Codespace (`codespace.ps1`).

## Learner
- Preparing for data engineering interviews. Three years of daily SQL and pandas practice (repo `daily-data-engineering-practice`): one problem per file, a known expected output, `m1`/`m2` approaches, a review, one knowledge-base line, a commit. Mirror that here.
- Knows PySpark DML syntax and the architecture, not the internals. Explain a new word the first time it appears, in chat, never as a lecture in the notebook.
- Never build courses, lessons, multi-step notebooks or "Learn" blocks. The user rejected all of them (old `practice/` notebooks deleted on 2026-12-31).
- Hint ladder in chat, only when asked: a nudge, a bigger hint, then the answer.
- Test the exact path the user will take before handing anything over: a fresh kernel, the real setup cell, wrong answers (must FAIL with a hint) and a reference answer (must be ACCEPTED), and the UI tab links through `localhost:8080`. State what was tested.
- Infra is mine. Never ask the user to forward ports, restart the cluster or `git pull`. Use `.\codespace.cmd up` / `status` / `down` and `gh codespace ssh/cp`.

## Problems
- One problem per notebook: `problems/<TOPIC>/<EASY|MEDIUM|HARD>/<NNN>_<snake_name>.ipynb`. Numbers: 1xx bucketing, then the next topic 2xx, in playlist order, with its file in `NOTES/`.
- Exactly 4 cells:
  1. Markdown: `# NNN. Title`, a `**LEVEL · Topic · Type**` line, a 2 to 4 line production scenario, the tables (text block, as in LeetCode), the settings line, **Output** (the names the grader reads), **Expected** (numbers).
  2. `# setup`: `sys.path` to the repo root, `from sparkcheck import start, check`, `spark, songs, listens = start("NNN")`, plus any problem objects. Hide anything that gives the answer away in a `setup_NNN()` in `sparkcheck.py`.
  3. `# m1`: empty for the user.
  4. `# check`: `check("NNN", <output>)`.
- Types: **Fix** (make a job meet a plan or result target), **Predict** (answer numbers read from a plan or the UI), **Explain** (an interview scenario answered in a few lines, reviewed in chat with the `maang-de-interviewer` skill).
- `sparkcheck.py` holds `start()`, the plan helpers and one `_pNNN` grader per problem in `PROBLEMS`. Each test prints PASS or FAIL, with a hint that names the knob or plan line to look at, never the answer. Compute targets from the plan or catalog; hard-code only row counts confirmed on the Codespace.
- Data: `songs` (1.43M rows) and one week of `song_listened` (2025-12-01 to 2025-12-07, 490,000 rows; every `song_id` matches). Settings from `start()`: AQE off, broadcast off, 8 shuffle partitions, Hive catalog in `{ROOT}/metastore_db`, warehouse `{ROOT}/spark-warehouse`.
- No solutions or outputs saved in the repo. Reference solutions live in the scratchpad test script.
- After the user is ACCEPTED: one entry in `knowledge_base_spark.md` (one idea, plain language, same format as their SQL knowledge base), tick the box in `LEARNING_PATH.md`.

## Infra facts
- The kernel runs on the Codespace and imports `sparkcheck.py` from there: after editing it, copy it with `gh codespace cp` (`up` also copies it).
- One app at a time: each takes both cores (`spark.cores.max=2`), and the embedded derby metastore allows one app. `start()` reports which app holds the cluster.
- `spark.ui.reverseProxy=true` must be set on the app, or the UI tab links jump to the master page. App UI: `http://localhost:8080` -> Running Applications -> `problem_NNN`. Never send the user to 4040, `internal.cloudapp.net` or `github.dev` links.
- `spark.sql.sources.parallelPartitionDiscovery.threshold=2000` avoids a 731-task listing job.
- `.devcontainer/`: Codespaces setup, `start-cluster.sh`, `start-jupyter.sh`. Don't change the cluster config without being asked.

## Workflow
- Build the next problems only when the user asks.
- Git identity for this repo: `akhandchauhan` / `coderasdhero@gmail.com`. Branch `main`. Commit and push only when the user asks. Commit message for a solved problem: `solved spark NNN question on <D> <Month>, <YYYY>`.
- Can't run Spark locally. Test on the Codespace over the Jupyter websocket or SSH, and validate notebooks as JSON with no outputs.
