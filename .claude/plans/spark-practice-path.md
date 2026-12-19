# Spark performance-tuning practice path (interview prep)

## Context
You are working through the "Ultimate Guide To Apache Spark Performance Tuning" playlist. You finished the join theory and watched up to about minute 32, where the sort merge join (SMJ) lab starts. You want to learn by running things in your Codespaces cluster (1 driver + 2 executors, 1 core and 1g each), with less theory and more execution. You want tasks, not solutions, ordered easy to hard, and each new notebook should combine more earlier concepts. The goal is interview readiness.

I could not read the playlist's video list because YouTube returned an empty page to my fetch. The path below uses the standard performance-tuning order. Once you paste the playlist's video titles, I'll reorder the notebooks to match it.

## Decisions already made
- Data: the existing `data/songs.csv` (1.43M rows) and `data/song_listened/` (~51M rows, 731 `listen_date=` partitions). No new data files. Skew is created inside the notebook.
- Format: each task has a goal, a blank code cell, a "verify in explain() / Spark UI" checklist and one spoken interview question. No solutions in the notebook.
- First notebook: 4 tasks, easy to hard.

## What gets built
All files are new. Nothing existing is edited except one README row.

1. `practice/01_sort_merge_join.ipynb`
   - Setup cell, copied from the session pattern in `dynamic_partition_pruning.ipynb`. Adds `spark.sql.autoBroadcastJoinThreshold=-1` and `spark.sql.adaptive.enabled=false` (so SMJ is forced and AQE can't rewrite it) and `spark.sql.shuffle.partitions=8`.
   - Task 1 (easy), "See the sort merge join": join one month of `song_listened` to `songs` on `song_id`. Read `explain()` and count the `Exchange hashpartitioning`, `Sort` and `SortMergeJoin` nodes. Verify: 2 Exchanges and 2 Sorts. Interview: why does SMJ need both sides shuffled and sorted?
   - Task 2 (medium), "Read the cost in the Spark UI": run the same join with `shuffle.partitions` at 2, 8 and 200. For each run, record task count, shuffle read/write size, spill and the slowest stage. Verify: task count in the Stages tab equals the setting. Interview: how do you choose the partition count?
   - Task 3 (medium-hard), "Remove the shuffle with bucketing": write both sides with `bucketBy(8, "song_id").sortBy("song_id")` using `saveAsTable`, join again, and confirm the plan has no Exchange and no Sort. Then try 8 buckets against 16 and describe what changes. Interview: when does bucketing pay off, and what does it cost?
   - Task 4 (hard), "Break it with skew": make `song_id` skewed in the notebook (about 30% of listens set to one hot id). Find the straggler task (max vs median duration in the Stages tab). Fix it two ways: AQE skew join (`spark.sql.adaptive.skewJoin.enabled`) and manual salting. Compare both. Also test null join keys. Interview: SMJ vs broadcast vs shuffle hash, and which would you pick here?
   - Ends with a short self-check list in markdown.

2. `LEARNING_PATH.md`: the roadmap with checkboxes. Planned order (each notebook has 4 tasks and re-uses one task from earlier ones):
   - 01 Sort merge join (above)
   - 02 Broadcast and shuffle hash joins, join hints, threshold behaviour. Compared against 01's numbers.
   - 03 AQE: coalesce partitions, runtime SMJ-to-broadcast switch, skew join. Re-runs 01 Task 4 with AQE on.
   - 04 Skew, salting, null keys, join order and multi-table joins.
   - 05 File layout: partition pruning, DPP, predicate pushdown, small files. Builds on the existing `dynamic_partition_pruning.ipynb`.
   - 06 Memory and caching: spill, executor memory, GC, cache vs persist. Builds on the existing `cache_vs_persist.ipynb`.
   - 07 Capstone: open-ended "this job is slow, find out why" scenarios that need joins, AQE, skew and layout together.
   Only notebook 01 is built now. The others are built as you reach them in the playlist.

3. `README.md`: add one row to the "What's in here" table for `practice/` and `LEARNING_PATH.md`.

## Constraints to respect
- Reuse the cluster setup from `.devcontainer/start-cluster.sh` and the session config from `dynamic_partition_pruning.ipynb`. Don't change them.
- Executors have 1g each, so tasks use one month or one quarter of `song_listened` (about 31 to 90 partitions) unless a task says "full table".
- Bucketed tables go under a gitignored folder (add `spark-warehouse/` to `.gitignore`).
- Notebooks must hold no outputs and no solutions.

## Verification
- Check that each notebook is valid JSON by loading it with `nbformat`, and that it has no outputs.
- I can't run Spark locally to prove the tasks work. I'll check the task logic by reading it against the data schema, and the real check is you running it in your Codespace.
- After you approve: commit and push to `main` with your configured identity. In the Codespace run `git pull`, start the cluster per the README, open `practice/01_sort_merge_join.ipynb` and check that the setup cell reports 3 executors.
