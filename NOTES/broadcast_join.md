# Broadcast join: what changes vs sort-merge join

Q2 (join `listens` to `songs`, then sum per `genre`), run with `F.broadcast(songs)`.

**Does broadcast save a stage because the songs shuffle didn't happen?** Partly right. You do save one stage (4 → 3), but the reason is different: **both join shuffles disappeared, not just the songs one.** The songs scan stage didn't go away either. It moved into its own job.

## Before (SMJ, query 13) vs after (broadcast, query 14)

| | SMJ | Broadcast |
|---|---|---|
| Jobs | 1 (job 24) | **2** (jobs 25, 26) |
| Exchanges (shuffles) | 3 | **1** (only by `genre`) |
| Stages | 4 (41–44) | **3** (45, 46, 47) |
| Tasks | 3 + 2 + 200 + 200 = 405 | 2 + 3 + 200 = **205** |
| Join-side shuffle | 30 MiB + 2 MiB | **0** |
| Rows into the last shuffle | 2,000 | **30** |
| Duration | 19 s | **11 s** |

## The new stages (from the task IDs)

| Job | Stage | Does | Tasks |
|---|---|---|---|
| 25 | 45 | Scan `songs`, collect to the driver, build a 9.5 MiB hash table, send it to executors | 2 (1064–1065) |
| 26 | 46 | Scan `listens` → join against the hash table → partial sum | 3 (1066–1068) |
| 26 | 47 | Final sum | 200 (1069–1268) |

- **`listens` was never shuffled.** Each of its 3 scan tasks joins its own rows against the full `songs` hash table. That removes the big shuffle (3,000,000 rows, 30 MiB) and all 200 sort tasks.
- **`songs` was not shuffled either, but it was still scanned** in stage 45. That stage sits in its own job, because `BroadcastExchange` collects to the driver first (time to collect: 3.0 s).
- The stage you lost is the **200-task join stage**. The join now runs inside the `listens` scan stage.
- **30 = 3 tasks × 10 genres.** The partial sum now runs on 3 scan tasks, not 200 join tasks.

**Interview line:** "A broadcast join removes the shuffle on both sides. The small table is collected to the driver and sent to every executor, and the big table joins in place inside its scan stage. It costs an extra job and driver memory, so it only fits when one side is small (default threshold 10 MB)."

---

# Why does a broadcast join create a new job?

`BroadcastExchange` needs the whole `songs` table **on the driver** before the join can start. Getting data onto the driver takes a `collect`, and a `collect` is an action, so it runs as its own job.

## The steps

| Step | Where | What happens | Job |
|---|---|---|---|
| 1 | Executors | Scan `songs` (2 tasks) | **Job 25** |
| 2 | Executors → driver | `collect` the 200,000 rows (3.0 s) | Job 25 |
| 3 | Driver | Build the hash table (9.5 MiB, 424 ms) | None (driver code) |
| 4 | Driver → executors | Send it as a broadcast variable (70 ms) | None |
| 5 | Executors | Scan `listens` and join each row against the hash table, then the final sum | **Job 26** |

## Shuffle vs broadcast

| | Shuffle Exchange | BroadcastExchange |
|---|---|---|
| Data path | Executor → disk → executor | Executor → **driver** → executors |
| Who manages it | The DAG scheduler, as a stage boundary inside the same job | Spark SQL, outside the scheduler |
| Result | New **stage** | New **job** |

- A shuffle is something the DAG scheduler understands, so it splits one job into stages.
- The scheduler doesn't know about a broadcast. The SQL engine runs the small side as a separate job (in a background thread), waits for the hash table, then submits the main job.
- That's why you count stages as Exchanges + 1 **but don't count BroadcastExchange**.

**Interview line:** "A broadcast join adds a job because the small side has to be collected to the driver first. That's an action. The driver builds the hash table and broadcasts it, and only then does the main job run."
