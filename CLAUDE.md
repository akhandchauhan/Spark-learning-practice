# Spark Learning Practice

Interview prep for data engineering. Runs in GitHub Codespaces on a standalone cluster (1 driver + 2 executors, 1 core and 1g each). Reset on 2027-01-01: all earlier practice material was deleted; the practice format is being decided again with the user.

## Learner
- Preparing for data engineering interviews. Three years of daily SQL and pandas practice. Knows PySpark DML syntax, joins and aggregations; does not know Spark internals (partitions on read, shuffle partitions, stages, tasks).
- Wants small doses: one concept at a time. Never build long courses or multi-step notebooks.
- Test the exact path the user will take before handing anything over, and say what was tested.
- Infra is mine: use `.\codespace.cmd up` / `status` / `down` and `gh codespace ssh/cp`. Never ask the user to forward ports or restart the cluster.

## Infra facts
- The app must set `spark.ui.reverseProxy=true`, or the UI tab links jump to the master page. App UI: `http://localhost:8080` > Running Applications > app name. Never send the user to 4040, `internal.cloudapp.net` or `github.dev` links.
- One app at a time (`spark.cores.max=2` takes both cores). An embedded derby metastore also allows only one app.
- Reading `data/song_listened` with the default settings starts a 731-task listing job; `spark.sql.sources.parallelPartitionDiscovery.threshold=2000` avoids it.
- `.devcontainer/`: `start-cluster.sh`, `start-jupyter.sh`. Don't change the cluster config without being asked.
- Can't run Spark on the laptop. Test on the Codespace.

## Workflow
- Git identity for this repo: `akhandchauhan` / `coderasdhero@gmail.com`. Branch `main`. Commit and push only when the user asks.
