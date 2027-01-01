"""Grader for the Spark problems in problems/. Use: start() in the setup cell, check() in the check cell."""
import datetime
import json
import os
import re
import time
import urllib.request

ROOT = os.environ.get("SPARK_PRACTICE_ROOT") or os.path.dirname(os.path.abspath(__file__))
WEEK = ("2025-12-01", "2025-12-07")


# ---------- session and data ----------

def start(problem):
    """Start the Spark session for a problem. Returns spark, songs, listens (one week)."""
    from pyspark.sql import SparkSession

    spark = (SparkSession.builder.master("spark://localhost:7077").appName(f"problem_{problem}")
             .config("spark.executor.cores", "1").config("spark.executor.memory", "1g")
             .config("spark.cores.max", "2")
             .config("spark.ui.reverseProxy", "true")
             .config("spark.ui.showConsoleProgress", "false")
             .config("spark.sql.shuffle.partitions", "8")
             .config("spark.sql.adaptive.enabled", "false")
             .config("spark.sql.autoBroadcastJoinThreshold", "-1")
             .config("spark.sql.sources.parallelPartitionDiscovery.threshold", "2000")
             .config("spark.sql.warehouse.dir", f"{ROOT}/spark-warehouse")
             .config("spark.hadoop.javax.jdo.option.ConnectionURL",
                     f"jdbc:derby:;databaseName={ROOT}/metastore_db;create=true")
             .enableHiveSupport()
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    n = 0
    for _ in range(30):
        n = spark.sparkContext._jsc.sc().getExecutorMemoryStatus().size()
        if n >= 3:
            break
        time.sleep(1)
    if n < 3:
        others = _running_apps(exclude=spark.sparkContext.applicationId)
        print("No executors yet: another notebook holds the cluster's 2 cores.")
        if others:
            print("Running apps:", ", ".join(others))
        print("Restart or close that notebook's kernel, then run this cell again.")
        return spark, None, None

    songs = (spark.read.option("header", "true")
             .schema("song_id LONG, title STRING, artist STRING, album STRING, "
                     "genre STRING, duration_sec INT, release_year INT")
             .csv(f"{ROOT}/data/songs.csv"))
    listens = (spark.read.parquet(f"{ROOT}/data/song_listened")
               .filter(f"listen_date between '{WEEK[0]}' and '{WEEK[1]}'"))
    print(f"Ready: songs, listens ({WEEK[0]} to {WEEK[1]}). Spark UI: http://localhost:8080")
    return spark, songs, listens


def _running_apps(exclude):
    try:
        with urllib.request.urlopen("http://localhost:8080/json/", timeout=5) as r:
            apps = json.load(r).get("activeapps", [])
        return [f"{a['name']} ({a['id']})" for a in apps if a["id"] != exclude]
    except Exception:
        return []


# ---------- plan helpers ----------

def plan(df):
    """Physical plan text, the same as df.explain()."""
    jvm = df.sparkSession._jvm
    return jvm.PythonSQLUtils.explainString(df._jdf.queryExecution(), "simple")


def exchanges(df):
    """Shuffles in the plan (Exchange nodes, not BroadcastExchange)."""
    return len(re.findall(r"(?<![A-Za-z])Exchange ", plan(df)))


def bucketed_scans(df):
    return plan(df).count("Bucketed: true")


def table_info(spark, name):
    """Num Buckets, Bucket Columns, Sort Columns of a table, or None if it does not exist."""
    if not spark.catalog.tableExists(name):
        return None
    rows = spark.sql(f"DESCRIBE EXTENDED {name}").collect()
    d = {r[0]: r[1] for r in rows}
    cols = lambda v: [c.strip(" `") for c in (v or "").strip("[]").split(",") if c.strip(" `")]
    return {"buckets": int(d["Num Buckets"]) if d.get("Num Buckets") else 0,
            "bucket_cols": cols(d.get("Bucket Columns")),
            "sort_cols": cols(d.get("Sort Columns")),
            "location": d.get("Location")}


# ---------- problem setup ----------

def setup_103(spark, songs):
    """The teammate's rebuilt songs table, bucketed like listens_b."""
    from pyspark.sql import functions as F
    l = table_info(spark, "listens_b")
    if not l or not l["buckets"]:
        print("listens_b is missing or not bucketed: solve 101 first.")
        return
    (songs.withColumn("song_id", F.col("song_id").cast("int"))
          .write.mode("overwrite").bucketBy(l["buckets"], "song_id").sortBy("song_id")
          .saveAsTable("songs_new"))
    print(f"songs_new written ({l['buckets']} buckets on song_id, like listens_b)")


# ---------- checks ----------

class _Report:
    def __init__(self):
        self.items = []

    def add(self, ok, label, hint=""):
        self.items.append((bool(ok), label, hint))
        return bool(ok)


def check(problem, *args, **kwargs):
    """Grade a problem. Prints PASS or FAIL per test, then the verdict."""
    title, fn = PROBLEMS[str(problem)]
    rep = _Report()
    try:
        fn(rep, *args, **kwargs)
    except Exception as e:  # a crash in the user's objects is a failed test, not a traceback
        rep.add(False, f"check could not run: {type(e).__name__}: {str(e).splitlines()[0][:200]}")
    print(f"{problem}. {title}")
    for ok, label, hint in rep.items:
        print(f"  {'PASS' if ok else 'FAIL'}  {label}")
        if not ok and hint:
            print(f"        hint: {hint}")
    passed = sum(ok for ok, _, _ in rep.items)
    if rep.items and passed == len(rep.items):
        d = datetime.date.today()
        print(f"\nACCEPTED ({passed}/{passed}). Add one line to knowledge_base_spark.md, then commit:")
        print(f'  solved spark {problem} question on {d.day} {d.strftime("%B")}, {d.year}')
    else:
        print(f"\nNOT ACCEPTED ({passed}/{len(rep.items)})")


def _active():
    from pyspark.sql import SparkSession
    return SparkSession.getActiveSession()


def _p101(rep, result):
    spark = _active()
    s, l = table_info(spark, "songs_b"), table_info(spark, "listens_b")
    if not rep.add(s and l, "tables songs_b and listens_b exist",
                   "write them with saveAsTable, not save(path)"):
        return
    rep.add(s["buckets"] > 0 and l["buckets"] > 0, "both tables are bucketed",
            "bucketBy(n, col) before saveAsTable")
    rep.add(s["bucket_cols"] == ["song_id"] and l["bucket_cols"] == ["song_id"],
            f"bucket column is song_id (songs_b {s['bucket_cols']}, listens_b {l['bucket_cols']})",
            "bucket on the join key")
    rep.add(s["buckets"] == l["buckets"],
            f"same bucket count (songs_b {s['buckets']}, listens_b {l['buckets']})")
    n = result.count()
    rep.add(n == 490_000, f"result rows = {n:,} (expected 490,000)")
    rep.add("genre" in result.columns, "result has columns from songs (genre)")
    e = exchanges(result)
    rep.add(e == 0, f"Exchange in plan = {e} (expected 0)",
            "read the tables with spark.table(), and look at what explain() says about each scan")
    b = bucketed_scans(result)
    rep.add(b == 2, f"scans with 'Bucketed: true' = {b} (expected 2)")


def _p102(rep, answer):
    spark = _active()
    if not rep.add(table_info(spark, "listens_b") and table_info(spark, "songs_b"),
                   "tables from 101 exist", "solve 101 first"):
        return
    q = _queries_102(spark)
    for k in ("q1", "q2", "q3"):
        actual = exchanges(q[k])
        got = answer.get(k) if isinstance(answer, dict) else None
        rep.add(got == actual, f"{k}: you said {got}, plan has {actual}",
                "now run explain() on it and find each Exchange")


def _queries_102(spark):
    lb, sb = spark.table("listens_b"), spark.table("songs_b")
    return {
        "q1": lb.join(sb, "song_id").groupBy("genre").count(),
        "q2": lb.groupBy("song_id").count(),
        "q3": spark.read.parquet(table_info(spark, "listens_b")["location"])
              .join(spark.read.parquet(table_info(spark, "songs_b")["location"]), "song_id"),
    }


def _p103(rep, result):
    spark = _active()
    l = table_info(spark, "listens_b")
    rep.add(l and l["bucket_cols"] == ["song_id"], "listens_b is still bucketed on song_id",
            "fix the songs side, not listens_b")
    n = result.count()
    rep.add(n == 490_000, f"result rows = {n:,} (expected 490,000)")
    rep.add("genre" in result.columns, "result has columns from songs (genre)")
    t = dict(result.dtypes).get("song_id")
    rep.add(t == "bigint", f"song_id type in result = {t} (expected bigint)")
    e = exchanges(result)
    rep.add(e == 0, f"Exchange in plan = {e} (expected 0)",
            "look at the join keys in explain(): is something wrapped around song_id?")
    b = bucketed_scans(result)
    rep.add(b == 2, f"scans with 'Bucketed: true' = {b} (expected 2)")


PROBLEMS = {
    "101": ("Daily join without a shuffle", _p101),
    "102": ("Predict the shuffles", _p102),
    "103": ("The shuffle came back", _p103),
}
