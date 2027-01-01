# Spark Learning Practice

Interview prep for data engineering. Since 2027-01-01 the user practises in **Google Colab** (Spark `local[2]`, AQE off). The Codespace setup was removed (it is in git history).

## Learner
- Preparing for data engineering interviews. Three years of daily SQL and pandas practice. Knows PySpark DML syntax, joins and aggregations; does not know Spark internals (jobs, stages, tasks, shuffle, shuffle read/write, partitions).
- Wants speed and small doses. Never build courses, lessons or multi-exercise notebooks.

## Format (agreed 2027-01-01)
- One question a day, as a notebook `daily/dayNN_<topic>.ipynb` pushed to `main` (not in chat). Each notebook: title, cells 1 to 3 (pip install pyspark, data, Spark UI link), the question, an empty query cell, the twist, a `Your answers` cell.
- The user opens it in Colab from GitHub and saves it back with File > Save a copy in GitHub. To review: `git pull` and read the saved notebook (answers and outputs).
- Each question: A normal query (e.g. filter, then groupBy, then max; later joins and windows) plus ONE small internals twist: count jobs or transformations, find the shuffle, read shuffle read/write, and point to the exact place in the Spark UI.
- After the user answers, review it like an interviewer and teach ONE new thing from what they saw, in a few lines.
- Build each day on the previous ones; move from simple queries to joins, windows, writes, skew, AQE.
- Data comes from cells 1 to 3: `songs` (CSV, 200,000 rows) and `listens` (parquet partitioned by `listen_date`, December 2025, 3,000,000 rows). Spark UI in Colab: `google.colab.output.serve_kernel_port_as_window(4040)`.
- I can't run Colab. Don't state exact numbers in a question unless they are certain; read them from the user's output.

## Workflow
- Git identity for this repo: `akhandchauhan` / `coderasdhero@gmail.com`. Branch `main`. Pushing the next day's notebook (and its README line) to `main` is the delivery route; other commits only when the user asks.
