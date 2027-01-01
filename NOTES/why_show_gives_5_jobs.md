# Why does `show()` give 5 jobs?

```python
df = (listens.filter(F.col("device") == "mobile")
      .groupBy("country")
      .agg(F.max("listen_duration_sec").alias("longest_listen")))
df.show()
```

Colab `local[2]` (2 cores), AQE off, `spark.sql.shuffle.partitions = 200`. One `show()`, **5 jobs**.

![query and output](images/show_jobs/query_and_output.png)

## 1. The query is 2 stages

| Stage | Plan boxes | Tasks |
|---|---|---|
| 1 (before the shuffle) | Scan parquet → Filter `mobile` → partial max per country → **shuffle write** | 3 (one per file chunk) |
| **Exchange** | the shuffle: `hashpartitioning(country, 200)` | |
| 2 (after the shuffle) | **shuffle read** → final max per country → rows to `show()` | 1 per shuffle partition (200 in total) |

## 2. Stage 1: 3 tasks

![scan parquet](images/show_jobs/scan_parquet.png)

![stage 10](images/show_jobs/stage_10.png)

| Task | Files | Rows read | Shuffle write |
|---|---|---|---|
| 15 | 27 | 1,306,451 | 8 rows (1 per country) |
| 16 | 27 | 1,306,453 | 8 rows |
| 17 | 8 (the leftovers) | 387,096 | 8 rows |
| **Total** | **62** | **3,000,000** | **24 rows, 1,728 B** |

- 62 files are packed into chunks of at most 128 MB (each file counts as its size + 4 MB): 27 + 27 + 8
- "number of partitions read: 31" = 31 `listen_date` folders, not Spark partitions
- Only 2 tasks run at once (2 cores), so task 17 starts when a core is free
- DPP 0 ms: not used, it only works in joins. GC time = JVM memory cleanup, small here

## 3. Shuffle write → shuffle read

1. Stage 1 tasks write their 24 rows to local disk, split by country into 200 shuffle partitions
2. Stage 2 waits until **all** stage 1 tasks are done
3. Stage 2 tasks fetch their partition's rows: **24 rows, 1,728 B read**

Only **8** of the 200 shuffle partitions get rows (one per country). 192 are empty.

## 4. `show()` = `take(21)`

| You write | Rows printed | Rows fetched |
|---|---|---|
| `show()` | 20 | 21 |
| `show(5)` | 5 | 6 |

The extra row tells it whether to print "only showing top 20 rows".

## 5. Why 5 jobs

`take(21)` does not read all 200 partitions at once. It loops:

- Run a job on some partitions, bring the rows to the driver
- **Stop** when it has 21 rows, **or** no partitions are left
- Otherwise run another job on more partitions

Only 8 rows exist, so it never reaches 21 and reads all 200. Keep a running total of partitions:

| Job | Partitions tried so far | Partitions this job reads (= 4 × partitions tried so far) | Total partitions tried after this job |
|---|---|---|---|
| 1st | 0 | 1 partition (the first job always reads 1) | 1 |
| 2nd | 1 | 4 × 1 = 4 partitions | 1 + 4 = 5 |
| 3rd | 5 | 4 × 5 = 20 partitions | 5 + 20 = 25 |
| 4th | 25 | 4 × 25 = 100 partitions | 25 + 100 = 125 |
| 5th | 125 | 4 × 125 = 500, but only 200 − 125 = 75 partitions are left, so 75 | 200, done |

After the 4-partition job, the next job reads 4 × 5 = 20 partitions, not 4 × 4 = 16. By then Spark has already read 5 partitions in total (1 + 4). The 4 is `spark.sql.limit.scaleUpFactor`.

## 6. What each job runs

| Job | Stage 1 (read + shuffle write) | Stage 2 (final max) tasks |
|---|---|---|
| 1st | **runs**, 3 tasks | 1 |
| 2nd | skipped | 4 |
| 3rd | skipped | 20 |
| 4th | skipped | 100 |
| 5th | skipped | 75 |

Every job lists stage 1, but its shuffle output is already on disk, so it is **skipped**. The files are read **once**.

## 7. Fixes

| Change | Jobs | Tasks after the shuffle |
|---|---|---|
| none (AQE off, `show()`) | 5 | 200 |
| `df.collect()` instead of `show()` | 1 | 200 |
| `spark.sql.shuffle.partitions = 8` | fewer | 8 |
| AQE on | 2 | 1 |
| `spark.sql.limit.initialNumPartitions = 200` (proof) | 1 | 200 |

![collect](images/show_jobs/collect.png)

## Interview lines

- "One action can start several jobs. `show()` is `take(21)`: it reads partitions in rounds and stops when it has enough rows."
- "A groupBy gives 200 shuffle partitions whatever the data size. For a tiny result, lower `spark.sql.shuffle.partitions` or turn on AQE."

Sources: [SPARK-30444 (one `show()`, 5 jobs)](https://issues.apache.org/jira/browse/SPARK-30444), [SPARK-40211 (take runs several jobs)](https://issues.apache.org/jira/browse/SPARK-40211)
