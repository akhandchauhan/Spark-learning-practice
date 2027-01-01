# How many tasks does a read create?

The scan box in the SQL tab gives you two numbers: **size of files read** and **number of files read**. Put them through 3 steps.

## The steps
1. `per core = (total size + files × 4 MB) / 2 cores`
2. `max piece = min(128 MB, max(4 MB, per core))`
3. Cut each file into pieces of at most `max piece`. Fill tasks with pieces, counting each piece as **its size + 4 MB**, until the next one would go over `max piece`.

## `listens` (44.8 MB, 62 files)

| Step | Math | Result |
|---|---|---|
| 1 | (44.8 + 62 × 4) / 2 = 292.8 / 2 | 146.4 MB |
| 2 | min(128, 146.4) | **128 MB** |
| 3 | Each file is 44.8 / 62 = 0.72 MB, counted as 0.72 + 4 = 4.72 MB. 128 / 4.72 is about 27 files per task | 27 + 27 + 8 = **3 tasks** |

## `songs` (8.6 MB, 1 file)

| Step | Math | Result |
|---|---|---|
| 1 | (8.6 + 1 × 4) / 2 = 12.6 / 2 | 6.3 MB |
| 2 | min(128, max(4, 6.3)) | **6.3 MB** |
| 3 | The 8.6 MB file is cut into 6.3 + 2.3 | **2 tasks** |

## Where the numbers come from
- **4 MB** is `spark.sql.files.openCostInBytes`: the cost Spark charges for opening each file.
- **128 MB** is `spark.sql.files.maxPartitionBytes`.
- **2** is your core count (`local[2]`).
- Many small files pack together into one task (`listens`). One big file gets cut into several (`songs`).

## Shortcut check
```python
print(listens.rdd.getNumPartitions())   # 3
print(songs.rdd.getNumPartitions())     # 2
```

## Interview line
"Read tasks come from total size, file count and cores. Spark caps each task at 128 MB and charges 4 MB per file, so many small files pack into few tasks and a big file is split into many."

---

# How many tasks does a stage after a shuffle create?

**Rule:** only an **Exchange** (a shuffle) makes new partitions. Every stage that reads from an Exchange has `spark.sql.shuffle.partitions` tasks: **200** by default, whatever the data size.

A HashAggregate, Sort or join does not make partitions. It runs inside whatever stage it lands in.

## Q2 (join + groupBy), AQE off

| Stage | Reads from | Does | Tasks |
|---|---|---|---|
| 1 | `listens` files | scan | 3 (from the read steps above) |
| 2 | `songs` file | scan | 2 (from the read steps above) |
| 3 | Exchange (200) | join + HashAggregate (partial) | **200** |
| 4 | Exchange (200) | HashAggregate (final) | **200** |
| | | **Total** | **405** |

- Stages 3 and 4 have 200 tasks because each one reads from an Exchange, not because of the two HashAggregates.
- **Proof:** remove the `groupBy` and only join. There is no HashAggregate at all, and stage 3 still has 200 tasks, because the join's Exchange is still there.
- The join stage has 200 tasks, not 400. Task *i* reads shuffle partition *i* from **both** sides (same `song_id` goes to the same partition number) and joins them.

## Shuffle read numbers (from the Exchange boxes)

| Exchange | Map tasks (write) | Reduce tasks (read) | Blocks read |
|---|---|---|---|
| `listens` by `song_id` | 3 | 200 | 600 = 3 × 200 |
| `songs` by `song_id` | 2 | 200 | 400 = 2 × 200 |
| partial agg by `genre` | 200 | 200 | 2,000 (only non-empty blocks: 200 × 10 genres) |

- Each map task writes one block per reduce partition, so blocks = map tasks × 200 (empty blocks are skipped).
- 10 genres hash into at most 10 of the 200 partitions, so about 190 tasks of stage 4 read nothing.

## Shortcut check
```python
print(spark.conf.get("spark.sql.shuffle.partitions"))   # 200: tasks of every stage after an Exchange
```
- AQE on (`spark.sql.adaptive.enabled=true`) merges small shuffle partitions after the shuffle, so the 200 can drop to a few tasks.

## Interview line
"Tasks after a shuffle equal `spark.sql.shuffle.partitions`, not the data size. The partition count comes from the Exchange, not from the aggregate or the join. Here 3 Exchanges give 4 stages and 3 + 2 + 200 + 200 = 405 tasks."
