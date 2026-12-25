# DYNAMIC PARTITION PRUNING (DPP)

- **+** = added by me (Spark docs / source / plain-English explanation)
- **~** = from your lecture video
- No mark = your own notes

## TL;DR

- DPP = **skip big-table partitions** that cannot match the join
- Small-table filter -> list of join keys -> big-table scan, **at runtime**
- A filter on the small table becomes a **partition filter** on the big table

## 1. Words you need

| Word | Meaning |
|---|---|
| + Fact table | Big table, one row per event (listening_activity). DPP prunes this one |
| + Dimension table | Small lookup table (songs). It carries the filter |
| + Partition | One folder on disk per value, e.g. listen_date=2023-06-04/ |
| + Pruning | Skipping data you do not need |
| + Equi-join | A join using =, e.g. listen_date = release_date |
| + Broadcast | Send a copy of a small table to every machine, so the big table does not move |
| + Exchange | Spark's word for moving data between machines. BroadcastExchange = "do a broadcast" |
| + Plan | Spark's step-by-step recipe for the query. df.explain() prints it |
| + PartitionFilters | The line in the plan that shows which folders the scan will keep |

## 2. Static partition pruning

![Static partition pruning (your notes)](images/dpp/user1.png)

- + Folders on disk: **listen_date=2023-06-04/** (from partitionBy)
- + Literal filter on the partition column -> **PartitionFilters** -> only that folder is read
- + Decided at **planning time**
- + In a join the value sits in the **other table** -> unknown at planning -> DPP

## 3. The problem

|  | songs | listening_activity |
|---|---|---|
| Role | Dimension | Fact |
| Partitioned | No | Yes, on listen_date |
| Filter | release_date > 2019-12-31 | None |

- ~ Join: **song_id = song_id** AND **listen_date = release_date**
- Static pruning cannot use a filter on the other table
- Without DPP: **2 full table scans**; all fact partitions are read, then discarded

![The problem: dimension filter vs fact scan (your notes)](images/dpp/user2.png)

## 4. DPP in one picture

![DPP in one picture (your notes)](images/dpp/user3.png)

- Prunes **fact** partitions using a filter on the **dimension**
- Value known only **at runtime**, after the dimension side runs
- **Spark 3.0+** (SPARK-11150), **on by default**
- Step 1: filter the **dimension** -> surviving join keys
- Step 2: push the keys to the **fact scan** (partition column)
- Step 3: read **only matching** partitions

## 5. How the dates travel inside Spark

- The big-table scan must know **which dates to keep**. The dates come from the small table. Four plan nodes carry them:

| Node | Plain meaning |
|---|---|
| + BroadcastExchange | Make the small list once (songs after the filter) and send a copy to every machine |
| + ReusedExchange | Reuse that same copy on the big-table side. songs is **not** read again |
| + SubqueryBroadcast | The **messenger**: takes only the date column from that copy and hands it to the big-table scan |
| + dynamicpruningexpression | The scan's rule: keep a folder only if its listen_date is in the messenger's list |

- + Example: songs after the filter -> dates **2023-06-04, 2023-06-17, 2023-06-27** -> the scan opens only those 3 folders out of 6

![How the dates travel inside Spark (illustrative)](images/dpp/dpp_plan.png)

- + What if the join is **not** a broadcast join?

| Join | Result |
|---|---|
| + Broadcast hash join | Reuse the broadcast -> prune (free) |
| + Sort-merge etc. | Nothing to reuse -> by default the filter is **dropped**, no pruning |

## 6. When does DPP fire?

![Will DPP fire? (illustrative)](images/dpp/dpp_decision.png)

- Most common reasons it does **not** fire:
  - ~ Big table **not partitioned** on the join column (e.g. join on song_id / artist_id)
  - + **No filter** on the small table
  - + **Sort-merge** join (small table too big to broadcast)
- + You cannot prune the side whose rows must all be kept (big table on the LEFT of a LEFT OUTER join)

## 7. Lecture demo

| Step | What the lecture did |
|---|---|
| 1 | ~ Read listening_activity (Parquet, partitioned on listen_date) |
| 2 | ~ Read songs (CSV, no partitions) |
| 3 | ~ release_date was a timestamp: renamed to release_date_time, added release_date with to_date() |
| 4 | ~ Filter release_date > '2019-12-31' |
| 5 | ~ Join on song_id and listen_date = release_date |
| 6 | ~ explain(), then Spark UI -> SQL tab |

- ~ Code (reconstructed from the lecture, paths are placeholders):

![Lecture demo code (PySpark)](images/dpp/dpp_code.png)

## 8. Reading the real plan (follow the numbers)

- Read it like a recipe. Each row is one node, in the order data flows

| # | Node in the plan | In plain words |
|---|---|---|
| 1 | ~ Scan csv (songs) | Read songs. PartitionFilters: [] because a CSV has no folders, so the whole file is read |
| 2 | ~ Filter | Keep songs with release_date > 2019-12-31 (78 rows) |
| 3 | ~ BroadcastExchange | Send the filtered songs to every machine. Made once |
| 4 | ~ ReusedExchange | Reuse that same copy on the listening_activity side. No second read |
| 5 | ~ SubqueryBroadcast | The messenger: pulls out just the release dates (about 1.2 KB) |
| 6 | ~ Scan parquet (listening_activity) | PartitionFilters contains dynamicpruningexpression(listen_date IN dynamicpruning#N): open only those date folders |
| 7 | ~ BroadcastHashJoin | Join the small songs list with the pruned listening rows |

- ~ In explain() songs looks read twice. The DAG shows **ReusedExchange**: it is read once
- ~ AQE (Spark adjusting the plan at runtime) is on, so the first plan says **SubqueryAdaptiveBroadcast**. The final plan says SubqueryBroadcast
- ~ The plan also shows a normal filter **listen_date > 2019-12-31** that Spark derived from the join. DPP then narrows it to 3 dates
- ~ Scan metrics from the lecture run:

| Metric | Static only | After DPP |
|---|---|---|
| Files read | 126 | 3 |
| Size of files read | 305.0 KiB | 9.4 KiB |
| Partitions read | - | 3 |
| Dynamic partition pruning time | - | 104 ms |

- ~ Real SQL DAG from the lecture (Spark 3.2.0):

![Real SQL DAG from the lecture (Spark 3.2.0)](images/dpp/lecture_dag.png)

- Check your own job:
  - df.explain() -> look for **dynamicpruning** in the listening scan
  - Spark UI -> SQL tab -> scan node -> **number of partitions read**, **dynamic partition pruning time**
  - + A/B test: run with enabled = false, compare partitions read and runtime

## 9. DPP vs the others

|  | Static pruning | DPP | Predicate pushdown |
|---|---|---|---|
| Decided | Planning time | Runtime | Planning time |
| Filter value | Literal | From the other side of a join | Known filter |
| Skips | Partition folders | Partition folders | Rows / row groups |
| Needs a join | No | Yes | No |

## 10. Likely questions

| Question | Answer |
|---|---|
| ~ What is SubqueryBroadcast? | The messenger that carries the join-key values (dates) from the small table's broadcast to the big table's scan |
| ~ Why is songs not read twice? | ReusedExchange: the broadcast copy is reused |
| + Can DPP change the result? | No. It only skips partitions that cannot match |
| + DPP vs broadcast join? | Broadcast avoids the shuffle. DPP avoids reading partitions. They combine |
| + Big table not partitioned on the join key? | Partition on it if the access pattern fits, Parquet pushdown, or runtime Bloom filter (3.3+, filters rows not partitions) |
| ~ Why add a release_date column? | release_date was a timestamp; to_date() makes it comparable with listen_date |

## 11. Advanced (less likely asked)

- + Benefit check, only when reuseBroadcastOnly = false: filter ratio x big-table size > small-table scan size
  - + Ratio = 1 - distinct(small key) / distinct(big key); **0.5** without stats

| Setting | Default | Meaning |
|---|---|---|
| spark.sql.optimizer.dynamicPartitionPruning.enabled | true | Main switch (public) |
| ...reuseBroadcastOnly | true | Prune only if the broadcast can be reused |
| ...useStats | true | Use distinct-count stats for the benefit check |
| ...fallbackFilterRatio | 0.5 | Ratio when stats are missing |
| + spark.sql.exchange.reuse | true | Lets Spark reuse the broadcast exchange |

- + Only **enabled** is public; the other four are **internal** (may change between versions)
