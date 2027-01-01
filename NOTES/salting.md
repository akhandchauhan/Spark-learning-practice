# SALTING

- **+** = added by me (Spark docs / source / plain-English explanation)
- **~** = from your lecture video
- No mark = your own notes

**TL;DR**

- Salting = add **randomness to a key** so one huge key is split across **many partitions**
- It fixes **data skew** in **joins** and **aggregations**
- Join: **random salt** on the big side, **all salts (explode)** on the other side, join on **(key, salt)**
- Aggregation: group by **(key, salt)** first, then group by **key** again (**two stages**)
- Price: an **extra step** and, for joins, the other side gets **bigger**

## 1. Words you need

| Word | Meaning |
|---|---|
| + Data skew | One key has far more rows than the others. One partition gets most of the data |
| + Shuffle partition | One slice of data after a shuffle. One task processes one slice |
| + Hash | A function that turns a value into a number. Same value, same number |
| + Modulo (%) | The remainder after division. x % 3 is always 0, 1 or 2 |
| + Straggler | The one slow task that everybody waits for |
| + Salt | A small random number added to the key. Key 1 becomes (1, 0), (1, 1) or (1, 2) |
| + SALT_NUMBER | How many salts exist: 0 to SALT_NUMBER - 1. It sets how many pieces a key is cut into |
| + Explode | Turn one row holding an array into one row per array element |
| + Partial aggregate | A count or sum computed on part of the data. Partials are combined later |

## 2. The problem: why skew happens

- ~ A shuffle decides the partition of every row with this rule: **partition = hash(key) % number of shuffle partitions**
- ~ Same key = same hash = **same partition**, always
- + Real Spark: **pmod(Murmur3 hash(keys), spark.sql.shuffle.partitions)**. The default is **200** partitions
- ~ So a key with **1 million** rows puts **1 million** rows into **one** partition

| What happens | Why it hurts |
|---|---|
| One task gets almost all rows | It runs long. This task is the **straggler** |
| The other tasks finish at once | Their cores sit idle |
| The stage ends only when the last task ends | The whole job is as slow as the biggest key |
| + A huge partition | Can spill to disk or run out of memory |

## 3. The idea of salting

![Salting idea for a join: hash rule before and after the salt](images/salting/s_join_1_concept.png)

- ~ Pick a **SALT_NUMBER** (3 here). It says **how much** you want to spread the data
- ~ Give every row a **random salt** from 0 up to SALT_NUMBER - 1 (0, 1 or 2)
- ~ Use **(value, salt)** as the new key. The rule becomes **hash(value, salt) % shuffle partitions**
- ~ Key 1 is now **three different keys**: (1,0), (1,1), (1,2). They hash to **different** partitions
- ~ Result: 1,000,000 rows become about **330K** per partition
- ~ The partition is still decided by a hash. Only the **input of the hash** changed

| SALT_NUMBER | Effect |
|---|---|
| ~ Too small | Data stays **jam-packed** in few partitions: still skewed |
| ~ Too big | **Tiny pieces** in many partitions: more tasks, more overhead |
| + Good starting point | About **hot-key size / target partition size**. Salt only as much as you need |

## 4. Salted JOIN, step by step

![Salted join: random salt, explode, join on value and salt](images/salting/s_join_2_explode.png)

| Step | What happens |
|---|---|
| 1 | ~ **Big skewed side:** add a **random** salt: salt = int(rand() * SALT_NUMBER) |
| 2 | ~ **Other side:** add an **array** [0 .. SALT_NUMBER - 1] to every row |
| 3 | ~ **Explode** the array: one row per salt. 10 keys x 3 salts = 30 rows |
| 4 | ~ **Join on (value, salt)** instead of only value |
| 5 | ~ The shuffle now spreads key 1 over 3 partitions |

- ~ **Why explode?** The big side picks a random salt. The other side must hold **every** salt for **every** key, or the picked salt finds no partner
- + Without the explode the join **silently loses rows** (inner join: no match, no output)
- + The result is **identical** to the unsalted join. Only the work is spread differently
- ~ **Explode is costly.** The other side grows **SALT_NUMBER times**
- ~ If one side is smaller, **explode the smaller one**. If both are similar, pick either
- + Why random is fine: a salt only has to be **valid on the other side**, not repeatable. A task retry can pick other salts and the join stays correct

## 5. Join demo (lecture)

| Step | What the lecture did |
|---|---|
| 1 | ~ **df_uniform:** 1,000,000 distinct values, spread over **12** partitions |
| 2 | ~ **df_skew:** value 0 appears **999,990** times (one partition). Values 1, 2, 3 appear 15, 10 and 5 times |
| 3 | ~ Plain join on value, then count rows per partition with spark_partition_id() |
| 4 | ~ SALT_NUMBER = spark.sql.shuffle.partitions = **3** |
| 5 | ~ Salt df_skew, salt + explode df_uniform |
| 6 | ~ Join on [value, salt] and count rows per partition again |

- **Setup:**

![Setup code: df_uniform, df_skew (PySpark)](images/salting/s_code_setup.png)

- **Before salting:** the join gives **one** partition with **1,000,005** rows

![Rows per partition before salting](images/salting/s_out_before.png)

- **Add the salt, explode the other side:**

![Add the salt and explode the other side (PySpark)](images/salting/s_code_salt.png)

- **Join on value and salt. After salting:** value 0 is spread over 3 partitions, about 333K each

![Salted join and rows per partition (PySpark)](images/salting/s_code_join_salt.png)

- ~ Before: **999,990** rows in one partition. After: **332,774 + 333,601 + 333,615** (sum 999,990)
- + SALT_NUMBER = shuffle partitions is the lecture's **shortcut**. It is not a rule. Choose it from the size of the hot key
- + F.rand() with no seed gives different salts on every run. That is fine here. Use F.rand(seed) if you want repeatable salts

## 6. Salted AGGREGATION, step by step

- ~ Goal: **count rows per value**
- ~ Simple way: **groupBy(value).count()**. The shuffle sends every 0 to the same partition

![Aggregation without salt: skewed partition 0](images/salting/s_agg_1_problem.png)

- ~ **Step 1: add a salt, then groupBy(value, salt).count()**. SALT_NUMBER = 4

![Aggregation step 1: add a salt, group by value and salt](images/salting/s_agg_2_salt.png)

- ~ The rule is now **hash(value, salt) % 4**. Value 0 becomes four keys, so it can reach **four** partitions
- ~ After the shuffle every partition holds about **250K** rows of value 0

![Partitions after the shuffle by value and salt](images/salting/s_agg_3_shuffled.png)

- ~ **count()** runs inside each partition. 250K rows collapse into **one partial row**

![Partial counts per partition](images/salting/s_agg_4_partial.png)

- ~ **Step 2: groupBy(value) and sum the partial counts.** A second, **small** shuffle brings the partial rows of one value together

![Aggregation step 2: sum the partial counts](images/salting/s_agg_5_final.png)

| Stage | What it does |
|---|---|
| 1 | ~ groupBy(value, salt) + count. **Heavy work**, spread over many tasks |
| 2 | ~ groupBy(value) + sum(count). **Light work**: only partial rows (at most keys x SALT_NUMBER) |

- **Code (lecture):**

![Salted aggregation code (PySpark)](images/salting/s_code_agg.png)

- + The second shuffle moves **partial rows**, not raw rows. That is why the extra stage is cheap
- + This is the same idea as Spark's own **partial aggregation** (partial_sum before the Exchange, final sum after). Salting just adds a **manual** partial step by (key, salt)

## 7. Which aggregates can be salted?

| Aggregate | Salted version |
|---|---|
| + count | Stage 1 count, stage 2 **sum** of counts |
| + sum | Stage 1 sum, stage 2 sum |
| + min / max | Stage 1 min / max, stage 2 min / max |
| + avg | Keep **sum** and **count**, divide at the end. Do **not** average the averages |
| + count(distinct), median | Do **not** combine like this. Partials cannot be merged. Use a different approach |

## 8. Salting vs the other fixes

| Option | When it fits | Limit |
|---|---|---|
| + **AQE skew join** | Sort-merge join, Spark 3.0+. Splits a big shuffle partition into smaller tasks. No code change | Only **sort-merge join**. Does not cover aggregation skew |
| + **Broadcast join** | One side is small. No shuffle of the big side | The small side must fit in memory |
| + **Salting** | Join or aggregation skew when AQE cannot help (aggregations, old Spark, AQE off, full outer join) | Extra code and an **exploded** side |

- + **AQE skew join (Spark docs):** on by default (spark.sql.adaptive.skewJoin.enabled = true). It splits skewed partitions **and replicates** the other side if needed
- + A partition is skewed if it is **larger than 5 x the median** (skewedPartitionFactor = 5.0) **and** larger than **256 MB** (skewedPartitionThresholdInBytes)
- + AQE is on by default since Spark **3.2.0**
- + Spark source (OptimizeSkewedJoin): the left side can be split for **Inner, Cross, LeftSemi, LeftAnti, LeftOuter**; the right side for **Inner, Cross, RightOuter**. **Full outer** joins are not handled
- + General practice (not in Spark docs): **salt only the hot keys**. Give normal keys salt 0 so the other side does not grow for every key

## 9. Likely questions

| Question | Short answer |
|---|---|
| What is data skew? | One key has far more rows than the others, so one partition and one task is much bigger |
| Why does salting work? | The shuffle hash now uses (key, salt). One key becomes SALT_NUMBER keys that go to different partitions |
| Why explode the other side in a join? | It must hold every salt for every key, or rows lose their partner |
| Which side do you explode? | The smaller one. It grows SALT_NUMBER times |
| Why is aggregation two-stage? | Stage 1 splits the hot key. Stage 2 combines the partials by key only |
| Why is stage 2 cheap? | It shuffles partial rows (at most keys x SALT_NUMBER), not raw rows |
| How do you pick SALT_NUMBER? | Hot-key size / target partition size. Too small: still skewed. Too big: tiny pieces |
| Can you salt avg or median? | avg: yes, with sum and count. Median or distinct count: not directly |
| When not to salt? | When AQE skew join already handles it, or one side can be broadcast |
| Is the result the same? | Yes. Salting changes where the work runs, not the answer |

## 10. Lecture quirks to remember

- ~ The lecture slide shows **SALT_NUMBER = 3** in one aggregation picture but draws **4** salts (0 to 3). The text and code use 4 in the diagrams and 3 in the notebook
- ~ The slides round **999,990** to **1M** and give key 3 a count of 3 in one picture. The demo data has **5**
- ~ The slides assume **hash(0, k) % 4 = k**. Real hashes can collide, so two salts can land on one partition
