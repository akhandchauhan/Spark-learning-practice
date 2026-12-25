# CACHE, PERSIST AND STORAGE LEVELS

- **+** = added by me (Spark docs / source / plain-English explanation)
- **~** = from your lecture video
- No mark = your own notes

**TL;DR**

- Cache = keep a DataFrame's result so Spark does **not recompute it** for every action
- It is **lazy**: nothing is stored until the first action runs
- **cache() = persist() with the default level** (DataFrame: **MEMORY_AND_DISK_DESER**)
- Use it when the **same DataFrame feeds 2 or more actions**
- A **storage level** = where (memory / disk), in what form (serialized or not), how many copies

## 1. Words you need

| Word | Meaning |
|---|---|
| + Transformation | A step that only adds to the plan (filter, withColumn). Nothing runs |
| + Action | A step that makes Spark run the plan (show, count, write) |
| + Lazy evaluation | Spark waits for an action, then runs the whole plan from the start |
| + DAG / lineage | The chain of steps from the file to the result |
| + Recompute | Run that chain again from the file. Every new action does this |
| + Cache | Save the result of a step so later actions start from it |
| + Serialized | Data packed into compact bytes. Small, needs CPU to unpack |
| + Deserialized | Data kept as ready-to-use JVM objects. Bigger, fast to read |
| + Replication | Number of copies on different machines (_2 = 2 copies) |
| + Spill | Move partitions that do not fit in memory to disk |

## 2. The problem: no cache

![Lazy evaluation drawing](images/cache/c_lazy.png)

- Lazy evaluation: the job runs only when an **action** is called
- ~ df1 = df_base + test_column_1 + birth_year, then show()
- ~ df2 = df_base + test_column_2 + birth_month, then show()
- ~ Each show() is an action, so Spark runs the whole chain again, **including df_base**
- ~ Correction to your note: df2 is built **only on df_base**, not on df1. df1 and df2 each rebuild df_base
- The Spark UI also shows a job for the Parquet read:

| Job | What it is | Input |
|---|---|---|
| 1 | ~ spark.read.parquet. Reading a file is not an action, yet a job appears: it only reads the **metadata** (schema) | 0 |
| 2 | ~ show on df_customers | 157.2 KiB |

- + Spark reads the Parquet file footers to get the schema, in a small job

![Setup code without cache (PySpark)](images/cache/c_code_without_cache.png)

- ~ Code reconstructed from the lecture (the Parquet path is a placeholder)

![df_customers preview](images/cache/c_data_customers.png)

![df_base preview](images/cache/c_data_base.png)

- ~ Both plans below run the same chain: **FileScan parquet -> Filter city = boston -> customer_group (CASE WHEN)**

![Physical plan of df1 without cache](images/cache/c_plan_df1.png)

![Physical plan of df2 without cache](images/cache/c_plan_df2.png)

- ~ customer_group belongs to df_base, yet it is built in the plan of df1 **and** of df2
  - It creates df_base again for df1
  - It creates df_base again for df2

## 3. With cache

![cache, unpersist and persist code (PySpark)](images/cache/c_code_with_cache.png)

- + **cache() is lazy**: it only marks df_base. The first action (show) fills it
- ~ Run df1 and df2 again: both now read df_base from memory

![DAG of df2 without and with cache](images/cache/c_dag_compare.png)

- Plan nodes you will see:

| Node | Meaning |
|---|---|
| + InMemoryRelation | The cached table: its columns and its **StorageLevel** |
| + InMemoryTableScan | Reads the cached table instead of the file |
| ~ Scan parquet | Still in the DAG, but it reads 0 rows |
| ~ customer_group | Not rebuilt. It is already inside the cache |

![Physical plan with cache (InMemoryRelation)](images/cache/c_plan_cached.png)

- ~ The CASE WHEN lines under InMemoryRelation only describe **how the cache was built**. They do not run again
- ~ InMemoryRelation shows StorageLevel(disk, memory, deserialized, 1 replicas) = the default level
- ~ The top Project adds only the new columns (test_column_2, birth_month)
- + A cache fills **partition by partition**, when an action computes them. **Fraction Cached** (Storage tab) shows how much is there
  - Run an action that touches every partition (for example count()) to fill it all

## 4. cache vs persist

|  | cache() | persist(level) |
|---|---|---|
| Storage level | Always the default | You choose |
| DataFrame default | MEMORY_AND_DISK_DESER | Same, if you pass nothing |
| Lazy | Yes | Yes |

- Cache and persist are the same. In cache you cannot use a storage level, but in persist you can pass the level
- ~ cache() is the same as persist() with the default level
- + persist() can only **set** a level on a DataFrame that has none yet. To change it: **unpersist() first** (as the lecture did)
- + unpersist(blocking=False): removes all blocks from memory and disk. It does not wait by default
- + Spark also drops old cached partitions by itself (least recently used) when memory fills
- + RDD default is MEMORY_ONLY. DataFrame default is MEMORY_AND_DISK (Scala) = MEMORY_AND_DISK_DESER (PySpark)

## 5. Storage levels

- + How to read a level name:

| Part of the name | Meaning |
|---|---|
| + MEMORY | Keep in RAM (fast) |
| + DISK | Keep on local disk (slower, roomy) |
| + MEMORY_AND_DISK | RAM first. Partitions that do not fit go to disk (spill) |
| + MEMORY_ONLY | Partitions that do not fit are **not cached** and are recomputed when needed |
| + SER / DESER | Serialized = bytes (small, CPU to read). Deserialized = JVM objects (big, fast) |
| + _2, _3 | Copies on different machines. Protects against losing an executor |
| + OFF_HEAP | Memory outside the JVM heap (needs off-heap enabled) |

- + Levels available in PySpark (from the source, StorageLevel flags):

| Level | Memory | Disk | Stored as | Copies |
|---|---|---|---|---|
| + MEMORY_ONLY | Yes | No | serialized | 1 |
| + MEMORY_ONLY_2 | Yes | No | serialized | 2 |
| + MEMORY_AND_DISK | Yes | Yes | serialized | 1 |
| + MEMORY_AND_DISK_2 | Yes | Yes | serialized | 2 |
| + MEMORY_AND_DISK_DESER (default) | Yes | Yes | deserialized | 1 |
| + DISK_ONLY | No | Yes | serialized | 1 |
| + DISK_ONLY_2, DISK_ONLY_3 | No | Yes | serialized | 2, 3 |
| + OFF_HEAP | Off-heap | Yes | serialized | 1 |

- + In **PySpark** MEMORY_ONLY and MEMORY_AND_DISK are flagged **serialized**. In Scala they are deserialized. This is why PySpark added MEMORY_AND_DISK_DESER
- ~ Seen in the lecture: default = **Deserialized**, 31.9 KiB. MEMORY_ONLY = **Serialized**, 19.6 KiB
- + Scala and Java also have MEMORY_ONLY_SER and MEMORY_AND_DISK_SER. Python does not need them: the RDD guide says Python objects are always pickled
- Your notes: the level list and the lecture's chart

![Storage level types and the lecture chart](images/cache/c_levels_doc.png)

- ~ The chart uses the generic JVM view (MEMORY_ONLY = deserialized objects: high space, low CPU)
- + How to pick (Spark docs):

| Situation | Pick |
|---|---|
| + Data fits in memory | The default. Most CPU-efficient |
| + Memory is tight | A serialized level (Scala / Java). In PySpark data is already serialized |
| + Recompute is expensive, or the step filters a lot | Add disk: MEMORY_AND_DISK |
| + Recompute is cheap | Avoid disk. Reading it back can be as slow as recomputing |
| + Need fast recovery after losing an executor | A replicated level (_2) |

- + Every level survives failures: lost partitions are recomputed from the lineage. Replicas only save the wait

## 6. Storage tab: what each level looks like

| Level used | Storage tab says | In memory | On disk |
|---|---|---|---|
| ~ default (cache) | Disk Memory Deserialized 1x Replicated | 31.9 KiB | 0.0 B |
| ~ MEMORY_ONLY | Memory Serialized 1x Replicated | 19.6 KiB | 0.0 B |
| ~ MEMORY_ONLY_2 | Memory Serialized 2x Replicated | 19.6 KiB | 0.0 B |
| ~ DISK_ONLY | Disk Serialized 1x Replicated | 0.0 B | 19.6 KiB |
| ~ DISK_ONLY_3 | Disk Serialized 3x Replicated | 0.0 B | 19.6 KiB |
| ~ MEMORY_AND_DISK_2 | Disk Memory Serialized 2x Replicated | 19.6 KiB | 0.0 B |

- ~ MEMORY_AND_DISK_2: disk stays 0.0 B because memory had enough room. Disk is used only when memory is full
- ~ The size shown stayed 19.6 KiB for 1x, 2x and 3x
- ~ Default level on the Storage tab (1 cached partition, 100%):

![Storage tab, default level](images/cache/c_tab_default.png)

- ~ After unpersist, then persist(MEMORY_ONLY):

![Storage tab, MEMORY_ONLY](images/cache/c_tab_memonly.png)

- ~ The other levels tried in the lecture:

![Storage tab for the other levels](images/cache/c_tab_levels.png)

## 7. Likely questions

| Question | Answer |
|---|---|
| ~ Why is the same DataFrame recomputed? | Lazy evaluation: every action reruns the plan from the file |
| + Does cache() run anything? | No. It marks the DataFrame. The first action fills the cache |
| ~ cache vs persist? | Same. cache() uses the default level. persist() lets you pick one |
| + What is the default level? | DataFrame: MEMORY_AND_DISK_DESER (Scala: MEMORY_AND_DISK). RDD: MEMORY_ONLY |
| + Memory is full. What happens? | MEMORY_ONLY: partitions that do not fit are recomputed. MEMORY_AND_DISK: they go to disk. Old partitions are evicted (LRU) |
| + How do I know the cache is used? | explain() shows InMemoryRelation and InMemoryTableScan. Storage tab shows level, Fraction Cached, size |
| + An executor is lost. Is cached data gone? | Lost partitions are recomputed from the lineage. A _2 level already holds a copy |
| ~ Change the level of a cached DataFrame? | unpersist() first, then persist(new level) |
| + When not to cache? | Used once, too big for the cluster, or cheap to recompute |
| + How do I free it? | df.unpersist(). spark.catalog.clearCache() clears everything |

## 8. Advanced (less likely asked)

- + Spark SQL caches in a **columnar** format: only the columns you use are scanned, compression is automatic

| Setting | Default | Meaning |
|---|---|---|
| spark.sql.inMemoryColumnarStorage.compressed | true | Pick a compression codec per column |
| spark.sql.inMemoryColumnarStorage.batchSize | 10000 | Rows per cached batch. Larger = better compression, more risk of OOM |

- + SQL: **CACHE TABLE t** is eager. **CACHE LAZY TABLE t** waits for the first use
- + Spark also keeps shuffle files by itself, even without persist. Still call persist on a result you will reuse
