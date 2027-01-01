# Spark Learning Practice

Interview prep for data engineering. Runs in GitHub Codespaces on a standalone cluster (1 driver + 2 executors, 1 core and 1g each). Reset on 2027-01-01: all earlier practice material was deleted. The plan below was agreed with the user on 2027-01-01.

## Learner
- Preparing for data engineering interviews. Three years of daily SQL and pandas practice. Knows PySpark DML syntax, joins and aggregations; does not know Spark internals (partitions on read, shuffle partitions, stages, tasks).
- Wants small doses and speed: more work in less time. Never build long courses, lessons or multi-step notebooks.

## Practice plan (agreed 2027-01-01)
- `LEARNING_PATH.md`: 20 sessions of 1 hour over 1 to 2 months. One notebook per session: `practice/sNN_<topic>.ipynb`, with 5 exercises. E1 to E4: a real query (read, join, aggregation, window, write) on the songs data plus ONE Spark-internals twist about that query. E5: a slow job to fix. Include joins and aggregations; the internals are learned through them.
- No pre-reading. The user tries first; explanations come after, in chat, at most 3 lines.
- `practice/helpers.py` has `jobs()`: prints the jobs since the last call (stages, tasks, input MB, shuffle MB, seconds), read from the driver's REST API.
- The user sends answers in chat; I review like an interviewer. Tick a box in `LEARNING_PATH.md` only when the user finishes a session.

## Where things run (user's rule, 2027-01-01)
- The user starts the Codespace themselves, in the browser, and runs everything there. I do NOT run anything on the Codespace (no `gh codespace ssh/cp`, no `codespace.cmd up`, no test runs) unless the user asks.
- Deliver new files by committing and pushing to `main`. The user pulls in the Codespace. Keep the Codespace checkout pull-clean: never commit a file that already exists there untracked.
- Since nothing is pre-run, check files statically before pushing (notebook JSON with no outputs, code cells parse, helpers compile) and say what was not run. Use numbers already measured (below) when reviewing answers; verify the rest against the user's own output.

## Measured on this cluster (Spark 3.5.0, 2 cores, AQE off)
- Partitions on read: `songs.csv` (94 MiB) 2; one day of listens 1; December 2025 (31 files) 2; all of 2025 21; all 731 days 41. December with `maxPartitionBytes` 16MB 16, 32MB 7, 64MB 4.
- songs.csv with a schema: reading starts 0 jobs; `count()` 1 job (2 tasks + 1); `show(5)` read 64 KB, 1 task.
- groupBy genre: 1 job, 2 + 200 tasks (shuffle.partitions 200). Join one month x songs, sort-merge: 2 Exchange, 2 + 2 + 200 tasks; broadcast: no Exchange.

## Infra facts
- The app must set `spark.ui.reverseProxy=true`, or the UI tab links jump to the master page. In the browser Codespace the UI is the **Ports** tab > port 8080 > Running Applications > app name. Never send the user to port 4040.
- One app at a time (`spark.cores.max=2` takes both cores). Restart the previous notebook's kernel first.
- Reading `data/song_listened` with the default settings starts a 731-task listing job; `spark.sql.sources.parallelPartitionDiscovery.threshold=2000` avoids it.
- `.devcontainer/`: `start-cluster.sh`, `start-jupyter.sh`. Don't change the cluster config without being asked.
- `codespace.cmd` / `codespace.ps1`: the old laptop route (local VS Code kernel and localhost tunnels). Not used now.

## Workflow
- Git identity for this repo: `akhandchauhan` / `coderasdhero@gmail.com`. Branch `main`. Pushing new practice files to `main` is the delivery route; other commits only when the user asks.
