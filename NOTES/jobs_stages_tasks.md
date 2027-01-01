# Jobs, stages and tasks (AQE on vs off, show vs collect)

Query: `listens.filter(device == 'mobile').groupBy('country').agg(max(listen_duration_sec))`

## 1. Two stages, always

The query has one Exchange, so the work is always **2 stages**: one before the shuffle and one after it.

What changes is how many **jobs** run them:

| Setup | Jobs | Why |
|---|---|---|
| AQE off + `show()` | 5 | `show()` reads the 200 partitions in rounds |
| AQE off + `collect()` | **1** | Both stages in one job |
| AQE on + `show()` or `collect()` | **2** | AQE runs the stage before the shuffle as its own job, checks the real shuffle size, then plans what comes after |

With AQE on:
- **Job 1** = stage 1: read, filter, partial max, shuffle write.
- **Job 2** = stage 2: shuffle read, final max, with the 200 partitions merged into **1 task**. Stage 1 also shows up in job 2, marked **skipped**.

So there are 2 stages of real work in every case. Only with AQE off and `collect()` do they run in a single job.

## 2. Counting stages

For one job: **stages = number of `Exchange` nodes + 1**.

| Query | Exchanges | Stages |
|---|---|---|
| `filter` + `select` only | 0 | 1 |
| `groupBy` + `max` | 1 | 2 |
| sort-merge join (both sides shuffled) | 2 | 3 (one per side, one for the join) |
| join + `groupBy` | 3 | 4 |

- Count the Exchanges in `explain()`. **`BroadcastExchange` does not count**: it builds the broadcast in a separate job, not as a stage of this one.
- Some actions add an Exchange themselves. For example, `.count()` on an aggregated DataFrame adds one stage.

## 3. Counting tasks

Each stage runs **one task per partition**:
- **Read stage:** one task per file chunk (3 here).
- **Stage after a shuffle:** one task per shuffle partition: 200, or fewer if AQE merges them.

## 4. Counting jobs: no exact formula

Start with 1 per action, then add what Spark adds on its own:

| Cause | Extra jobs |
|---|---|
| `show()` / `take()` | rounds until it has enough rows (the 5 jobs) |
| AQE on | the stage before each shuffle runs as its own job, about 1 job per shuffle + 1 |
| broadcast join | +1 to build the broadcast table |
| `orderBy` | +1 to sample the data for the sort ranges |
| CSV with `header` / `inferSchema` | extra jobs at read time |

So for jobs: predict roughly, then check the **Jobs** tab.

## 5. Why tasks and stages can be calculated but jobs can't

The hierarchy is job → stages → tasks. But each level is decided by something different:

| Level | Decided by | Known before running? |
|---|---|---|
| Tasks | number of partitions | yes: file sizes and `shuffle.partitions` |
| Stages | Exchanges in the **plan** | yes: `explain()` |
| Jobs | the **action**, and decisions made **while running** | often not |

The plan tells you **what** work exists (2 stages, 3 + 200 tasks). It does not tell you **how many times the driver starts that work**. That is decided at runtime:

- **`show()`:** starts a job, looks at how many rows came back, then decides whether to start another. It depends on the **data**: with 8 rows it took 5 jobs, with 1,000 rows it would be 1.
- **AQE:** runs the stage before the shuffle, looks at the real shuffle size, then plans the rest. That creates a job boundary in the middle.
- **Broadcast join:** the driver runs a separate job to collect the small table first.

Proof: the **same plan** gave **5 jobs with `show()`** and **1 job with `collect()`**. Same stages, same tasks, different number of jobs.

## Interview lines

- "Stages = shuffles + 1, tasks = partitions per stage, jobs = at least 1 per action, plus extra from `show`/`take`, AQE, broadcasts and sorts."
- "Stages and tasks come from the plan. Jobs come from how the action runs that plan, and that can depend on the data."
