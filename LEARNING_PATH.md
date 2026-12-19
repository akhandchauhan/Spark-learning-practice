# Learning path: Spark performance tuning (interview prep)

Follows the "Ultimate Guide To Apache Spark Performance Tuning" playlist. Each notebook has 4 tasks, easy to hard, plus an interview question per task. No solutions. Each notebook re-uses a task from earlier ones, so the concepts pile up.

Setup: see `README.md`. Data: `data/songs.csv` and `data/song_listened/` from `generate_songs_data.py`.

- [ ] 01 Sort merge join: `practice/01_sort_merge_join.ipynb` (explain plan, shuffle partitions in the UI, bucketing, skew and null keys)
- [ ] 02 Broadcast and shuffle hash joins, join hints, threshold behaviour. Compared against 01's numbers.
- [ ] 03 AQE: coalesce partitions, runtime sort-merge-to-broadcast switch, skew join. Re-runs 01 Task 4 with AQE on.
- [ ] 04 Skew, salting, null keys, join order, multi-table joins
- [ ] 05 File layout: partition pruning, dynamic partition pruning, predicate pushdown, small files
- [ ] 06 Memory and caching: spill, executor memory, GC, cache vs persist
- [ ] 07 Capstone: open-ended "this job is slow, find out why" scenarios that combine everything

Only 01 exists so far. The next notebook is built when you finish the previous one. If the playlist order differs, the order above changes to match it.
