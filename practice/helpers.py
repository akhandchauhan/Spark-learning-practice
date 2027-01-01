"""jobs(): print the Spark jobs that ran since the last call (what the Jobs and Stages tabs show)."""
import json
import urllib.request

_seen = set()


def _get(spark, path):
    sc = spark.sparkContext
    url = f"{sc.uiWebUrl}/api/v1/applications/{sc.applicationId}/{path}"
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r)


def jobs(spark=None):
    """Jobs since the previous call: tasks, input read, shuffle, time."""
    from pyspark.sql import SparkSession
    spark = spark or SparkSession.getActiveSession()
    stages = {s["stageId"]: s for s in _get(spark, "stages")}
    new = sorted((j for j in _get(spark, "jobs") if j["jobId"] not in _seen), key=lambda j: j["jobId"])
    if not new:
        print("no new jobs")
        return
    print(f"{'job':>4} {'stages':>6} {'tasks':>5} {'input MB':>9} {'shuffle MB':>10} {'sec':>5}  action")
    for j in new:
        _seen.add(j["jobId"])
        run = [stages[i] for i in j["stageIds"] if i in stages and stages[i]["status"] != "SKIPPED"]
        inp = sum(s["inputBytes"] for s in run) / 2**20
        shf = sum(s["shuffleWriteBytes"] for s in run) / 2**20
        sec = ""
        if j.get("submissionTime") and j.get("completionTime"):
            from datetime import datetime
            f = "%Y-%m-%dT%H:%M:%S.%fGMT"
            sec = f"{(datetime.strptime(j['completionTime'], f) - datetime.strptime(j['submissionTime'], f)).total_seconds():.1f}"
        tasks = j["numTasks"] - j.get("numSkippedTasks", 0)
        print(f"{j['jobId']:>4} {len(run):>6} {tasks:>5} {inp:>9.1f} {shf:>10.1f} {sec:>5}  {j['name'][:40]}")
