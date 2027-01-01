# Learning path

20 sessions of 1 hour, 5 a week (about 4 weeks, with slack for a 1 to 2 month plan).
Each session is one notebook with 5 exercises:

- **E1 to E4: query + twist.** Write a real query (read, join, aggregate...) on the songs data, then answer one Spark question about that same query.
- **E5: fix a slow job.** Working but slow code. Find the problem in `explain()` or the Spark UI and make it faster.

You send your answers, I review them like an interviewer. The explanation comes after you try.

## Phase 1: how a query runs (must-know)
- [ ] S1 Read: CSV vs parquet, lazy evaluation, jobs per action, partitions on read
- [ ] S2 Filter and select: column pruning, filter pushdown, partition pruning, reading `explain()`
- [ ] S3 GroupBy and aggregations: shuffle, stages, 200 shuffle partitions, partial vs final aggregate
- [ ] S4 Joins: sort-merge join, broadcast join, broadcast threshold, join on the wrong type
- [ ] S5 Window, distinct, orderBy: extra shuffles and sorts, a window without `partitionBy`
- [ ] S6 Write: output files = tasks, `partitionBy`, coalesce vs repartition before a write, small files

## Phase 2: making it fast
- [ ] S7 repartition vs coalesce, choosing the partition count
- [ ] S8 cache and persist: when it helps, when it hurts, storage levels
- [ ] S9 AQE: coalescing shuffle partitions, switching to broadcast, skew split
- [ ] S10 Data skew: finding the straggler task, salting
- [ ] S11 Partition pruning and dynamic partition pruning
- [ ] S12 Bucketing: joins without a shuffle

## Phase 3: production problems
- [ ] S13 Spill and executor memory
- [ ] S14 File formats and small files on read
- [ ] S15 UDFs vs built-in functions
- [ ] S16 Tune a full daily pipeline end to end

## Phase 4: interview rounds
- [ ] S17 to S20 Mock rounds: predict stages and tasks, debug a slow job, scenario questions, "say it live" answers
