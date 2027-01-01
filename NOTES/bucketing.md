# BUCKETING

- **+** = added by me (Spark docs / source / plain-English explanation)
- **~** = from your lecture video
- No mark = your own notes

**TL;DR**

- Bucketing = split a table into a **fixed number of buckets** by the hash of a column, **when you write it**
- Same key = same bucket, in **both** tables
- Wins: **join and groupBy without a shuffle**, and **bucket pruning** for filters
- Works only for **tables** (saveAsTable)
- A bucket is a **label on a row, not a file**. One bucket can be **several files** (tasks x buckets). **repartition before the write** gives 1 file per bucket
- Use it for **high-cardinality** columns, where partitionBy would create too many folders

## 1. Words you need

| Word | Meaning |
|---|---|
| + Bucket | One slice of a table. Rows whose hash(column) % N gives the same number sit together |
| + Hash | A function that turns a value into a number. Same value, same number |
| + Modulo (%) | The remainder after division. x % 4 is always 0, 1, 2 or 3 |
| + Cardinality | How many unique values a column has. High = many (product_id) |
| + Shuffle | Moving rows between machines so equal keys meet. Slow |
| + Exchange | The plan node that does a shuffle |
| + Sort-merge join | Sort both sides by the key, then merge. Needs equal keys on the same partition |
| + Bucket pruning | Read only the bucket that can hold the key |
| + Small-file problem | Too many tiny files make listing and reading slow |

## 2. The problem: how to store orders

- Task: **filter**, **groupBy** or **join** orders on **product_id** (a high-cardinality column)

| Storage | Filter product_id = x | Join on product_id | Problem |
|---|---|---|---|
| 1. As is (one big file) | Scan **all** rows | **Shuffle** + sort + merge | Not a good approach |
| 2. partitionBy product_id | Read one folder | Possible, but too many folders | **Small-file problem** |
| 3. Bucketing (4 buckets) | Read **one bucket** | Sort + merge only | Number of buckets is fixed |

![Lecture banner: Spark computes h(product_id) % 4](images/bucketing/b_callout.png)

## 3. How bucketing works

![Rows of orders and products split into 4 buckets (lecture data)](images/bucketing/b_buckets.png)

- Step 1: pick the column (product_id) and the number of buckets (4)
- Step 2: for each row, **bucket = h(product_id) % 4**
- Step 3: rows with the same bucket number are written together
- Do the same for **both** tables, with the **same column and the same N**
- ~ Join: the same keys now sit in the **same bucket number** on both sides. The shuffle is already done. Only sort + merge are left
- ~ Group by works the same way: equal keys are already together, so only the aggregation is left
- ~ It pays off when you **repeat** the join. Writing the buckets is a one-time cost
- + Precisely: task k reads bucket k of both tables, so no shuffle is needed
- ~ The lecture uses h(x) = x to keep the maths simple
- + Real Spark: **pmod(Murmur3 hash(column), N)**. It is **not** compatible with Hive's bucketing

## 4. Buckets and files: is there one file per bucket?

- **Not by default.** A bucket is a **label on each row**, not a file
- Spark gives every row a bucket number: **pmod(hash(user_id), 3)** = 0, 1 or 2
- **Tasks write the files**, not buckets. Each task holds a random mix of rows, so it writes **one file for every bucket it has rows of**
- So **files = tasks x buckets** (at most). One bucket is a **group of files**

![Files per bucket: 6 files without repartition, 3 with](images/bucketing/b_files.png)

- + A bucket is **not split into partitions**. The write **tasks** (in-memory partitions) are what split one bucket into **several files**
- + Source: each task opens **one file per (partition folder, bucket id)**. The bucket id sits at the end of the file name: **part-00000-<id>_00002.c000.snappy.parquet** = bucket 2. Spark uses it to find the bucket of a file
- **The fix:** send all rows of one bucket to **one task** before the write

![repartition before bucketBy (PySpark)](images/bucketing/b_repartition.png)

- + repartition(3, "user_id") hashes rows with the **same function** as the bucket id (pmod of the Murmur3 hash), so task k gets exactly the rows of bucket k
- + The number in repartition must **equal** the bucket count, with the **same columns**. Otherwise tasks mix buckets again
- + Price: one **shuffle** at write time. A big bucket becomes **one big file**, so choose N from the size rule in section 8

| Write | What happens | Files |
|---|---|---|
| bucketBy only | Every task writes a file for each bucket it holds | Up to **tasks x buckets** |
| repartition(N, col) + bucketBy(N, col) | Task k holds only bucket k | **N files**, 1 per bucket |
| + partitionBy(dt) + bucketBy | A **folder** per dt value. Each folder has its own bucket files | Up to **dt values x buckets** (x tasks) |
| + maxRecordsPerFile set | A file is closed and a new one opened after that many rows | **More** files |

![Folder layout with partitionBy and bucketBy (illustrative)](images/bucketing/b_files_tree.png)

- **partitionBy is separate:** it makes **folders**. Every folder gets its own set of bucket files
- + **Reading:** Spark makes **one task per bucket**. It reads **all files** of that bucket, so several files per bucket still join **without a shuffle**
- + Small catch: with the legacy setting spark.sql.legacy.bucketedTableScan.outputOrdering = true, Spark skips the Sort only if **every bucket has 1 file**. Files are sorted one by one, not together. The default is false, so the Sort stays anyway

## 5. Filter, join, groupBy: what changes

| Operation | Without bucketing | With bucketing | Plan clue |
|---|---|---|---|
| ~ filter product_id = x | Scan all rows | **Bucket pruning**: scan 1 of 4 buckets | SelectedBucketsCount: 1 out of 4 |
| ~ join on product_id | **2 Exchange**, 2 Sort, merge | Sort + merge. **No Exchange** | No Exchange nodes |
| ~ groupBy product_id | **Exchange** hashpartitioning, then final sum | Partial sum + final sum. **No Exchange** | No Exchange node |

## 6. Lecture demo

| Step | What the lecture did |
|---|---|
| 1 | ~ Two tables: **orders** (order, customer, product, quantity, amount) and **products** (name, category, brand, price) |
| 2 | ~ Join without bucketing, then explain() |
| 3 | ~ Write both tables with bucketBy(4, product_id) + saveAsTable |
| 4 | ~ Read them back with spark.table, join, explain() |
| 5 | ~ Group by product_id with and without buckets, explain() |
| 6 | ~ Filter product_id = 1 on the bucketed table, explain() |

- **Join without bucketing** (an Exchange on **each** side):

![Join without bucketing: plan with an Exchange on each side](images/bucketing/b_join_plain.png)

- **Write the buckets, read them back, join:**

![Write both tables bucketed, read back, join](images/bucketing/b_write_bucketed.png)

- + Bucketing needs a **table**: Spark keeps the bucket layout in the metastore, so read with **spark.table(...)**
- ~ The files land in the **spark-warehouse** folder, one folder per table
- **Join with bucketing**: the Exchange nodes are gone

![Join with bucketing: plan without Exchange](images/bucketing/b_join_bucketed_plan.png)

- ~ The Sort stays, because the lecture wrote no sortBy
- **groupBy without bucketing:**

![Aggregation without bucketing: plan with Exchange](images/bucketing/b_agg_plain.png)

- **groupBy with bucketing:**

![Aggregation with bucketing: plan without Exchange](images/bucketing/b_agg_bucketed.png)

- ~ Still a partial sum and a final sum: one bucket can hold several partitions
- **Bucket pruning:** filter on the bucket column

![Bucket pruning: SelectedBucketsCount 1 out of 4](images/bucketing/b_pruning.png)

- ~ Spark scanned **1 of 4** buckets and skipped the other 3
- In the images above:
  - ... = columns and details cut to fit
  - <-- SHUFFLE = my note, not part of the plan output

## 7. Which joins avoid the shuffle?

| Case | Result |
|---|---|
| ~ Both bucketed, **same N**, join on the bucket column | **No shuffle**. Best case |
| ~ Both bucketed, **different N** (X and Y) | One side is shuffled into the other's N. Still OK |
| ~ Bucketed on product_id, but join on **another column** | **Full shuffle**. The buckets do not help |

- + Spark 3.1+: **spark.sql.bucketing.coalesceBucketsInJoin.enabled** (default false)
  - The side with more buckets is coalesced to the smaller N. Needs the bigger N to be divisible by the smaller
  - Less shuffle, but less parallelism

## 8. How many buckets?

- ~ **number of buckets = dataset size / optimal bucket size**
- ~ Optimal bucket size: **128 to 200 MB** (the lecturer's rule of thumb, not in the Spark docs)
- ~ Example: 1 GB = 1000 MB / 200 MB = **5 buckets**
- ~ Dataset size from your link (an approximation):

| Symbol | Meaning |
|---|---|
| M | Size in megabytes = **(N x V x W) / 1024^2** |
| N | Number of records (rows) |
| V | Number of variables (columns) |
| W | Average width of a variable, in bytes |

- Widths to use for W:

| Type | Width (bytes) | Spark type |
|---|---|---|
| Integer, small | 1 | + ByteType |
| Integer, medium | 2 | + ShortType |
| Integer, large | 4 | + IntegerType (8 for LongType) |
| Float, single precision | 4 | + FloatType |
| Float, double precision | 8 | + DoubleType |
| String | Maximum length | + StringType |

- ~ Worked example from your link: 20,000 rows, 20 columns
  - 1 string (20) + 10 small ints (10) + 4 ints (8) + 5 floats (20) = 58 bytes in total
  - W = 58 / 20 = 2.9 bytes
  - M = 20,000 x 20 x 2.9 / 1024^2 = **1.13 MB**
- + Illustrative Spark case: 50 million rows, 6 columns, W = 8 bytes
  - M = 50,000,000 x 6 x 8 / 1024^2 = about 2,289 MB
  - Buckets = 2,289 / 200 = 11.4, so use **12**
- **Why use a formula and not just the size of the 1 GB file?**

| Reason | Explanation |
|---|---|
| + File size is not data size | Parquet is compressed and encoded, CSV is text. The same rows give different MB on disk |
| + The formula counts the raw data | Rows x columns x bytes per value: the uncompressed size, in the units Spark works with in memory |
| + Often there is no file | A DataFrame after joins and filters has rows and a schema, but no file to look at |
| + You decide before writing | The bucket count is fixed at write time. The formula tells you N first |
| ~ One scan is enough | You only need N (a count). After that the buckets are reused many times |

- + Why the numbers differ:
  - Formula = raw size (about the data in memory)
  - Parquet files on disk are smaller, so bucket files can end up below 128 MB
  - Write once, look at the real file sizes, then adjust N
- + Spark docs: the most accurate way to size memory is to **cache the data and read the Storage tab**
- + Caveats of the formula:
  - The width table comes from a general statistics reference, not from Spark
  - Strings count at maximum length, so it over-estimates
  - It ignores nulls, compression and JVM overhead
- + Limit: spark.sql.sources.bucketing.maxBuckets = 100000

## 9. Likely questions

| Question | Answer |
|---|---|
| ~ Partition vs bucket? | Partition = one folder per value, needs few unique values. Bucket = a fixed number of files by hash, works for any number of unique values |
| + Can I use both? | Yes: partitionBy and bucketBy on one table (Spark docs) |
| + Can I bucket a plain file path? | No. Bucketing works only with saveAsTable. Read back with spark.table |
| + Why is there still a Sort? | Bucketing does not sort. Add sortBy(col) on write to sort inside each bucket |
| + One file per bucket? Many small files? | Not by default: each write task writes a file for every bucket it holds (tasks x buckets). repartition(N, col) before the write gives one file per bucket. See section 4 |
| + Compatible with Hive bucketing? | No. Spark uses a different hash function |
| + Is it on by default? | Yes: spark.sql.sources.bucketing.enabled = true. Set false and Spark treats the table as a normal table |
| + Does Spark always use the bucketed scan? | No. With autoBucketedScan (3.1+, default true) it skips it when the query has no join or groupBy to use it, or an Exchange sits in between |
| ~ When is bucketing not worth it? | A one-off join, a table small enough to broadcast, or a different join column |

## 10. Advanced (less likely asked)

| Setting | Default | Meaning |
|---|---|---|
| spark.sql.sources.bucketing.enabled | true | false = bucketed tables are read as normal tables |
| spark.sql.sources.bucketing.autoBucketedScan.enabled | true | Use the bucketed scan only when it helps |
| spark.sql.sources.bucketing.maxBuckets | 100000 | Maximum number of buckets |
| spark.sql.bucketing.coalesceBucketsInJoin.enabled | false | Coalesce the bigger side when the bucket counts differ |
