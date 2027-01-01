# Does schema inference create a new stage?

**True, with one catch.** Schema inference never adds a stage to your query's job. It runs **separate jobs** at `spark.read` time, before your query starts.

| Read | Extra jobs when you call `spark.read` | What the job does |
|---|---|---|
| CSV, `header=True` | 1 | Reads the first line to get column names |
| CSV, `header=True, inferSchema=True` | 2 | First line, then a **full scan** of the file to guess types |
| CSV with `.schema(...)` | 0 | Nothing to find out |
| Parquet | 1 (tiny, 1 task) | Reads the schema from a file footer |
| Parquet with `.schema(...)` | 0 | Footer not needed |

- Each of these jobs has **1 stage**, because there is no shuffle.
- Your query's plan (4 stages for Q2) is the same either way. The schema is already fixed before the plan is built.
- **Your UI shows this:**
  - Query 7 (`csv at`) = job 14, the header read.
  - Jobs **15 and 16** are missing from the SQL tab. They should be the inferSchema scan and the parquet footer read, which are plain RDD jobs, so they show only in the **Jobs tab**. Open jobs 15 and 16 there to confirm.
- **Cost:** `inferSchema` reads the whole CSV one extra time. That's nothing for 8.6 MB, but for 100 GB it's a full second scan. It also guessed `int` for `song_id`, which caused the `cast(... as bigint)` in your join.

## Interview line
"Schema inference doesn't change the query's stages. It runs extra jobs at read time, and for CSV `inferSchema` that's a full extra scan. In production I pass an explicit schema."
