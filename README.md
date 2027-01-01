# Spark Learning Practice

PySpark practice on a Spark standalone cluster with **1 driver + 2 executors**, running in GitHub Codespaces. You edit and run the notebooks in your **local VS Code**. The code runs on the Codespace.

```
Laptop (VS Code)                          Codespace (one VM)
 notebook .ipynb  -- localhost:8888 -->    Jupyter server -> kernel = Spark driver
 browser          -- localhost:8080 -->    Master UI (also serves the app UI)
                                           Master spark://localhost:7077
                                           Worker 1 -> Executor 1 (1 core, 1g)
                                           Worker 2 -> Executor 2 (1 core, 1g)
```

## Every day

```powershell
.\codespace.cmd up       # starts the Codespace, cluster, Jupyter and the localhost tunnels (about 1 minute)
.\codespace.cmd status   # what is running
.\codespace.cmd down     # when you finish: closes the tunnels and stops the Codespace
```

`up` prints the kernel URL and the Spark UI link. Nothing else to start or forward.

### One-time setup
1. Install the GitHub CLI and sign in: `gh auth login --web --scopes codespace`
2. Create the Codespace on GitHub: **Code** -> **Codespaces** -> **Create codespace on main** (it installs Java 17 and PySpark and generates the data, 5-10 min).
3. In VS Code install the **Jupyter** extension.
4. Run `.\codespace.cmd up`, open a notebook, click the kernel picker (top right) -> **Select Another Kernel** -> **Existing Jupyter Server** -> paste the URL that `up` printed (`http://127.0.0.1:8888/?token=...`) -> **Python 3**. VS Code remembers it. The token never changes.

### Solving a problem
1. Open a notebook in `problems/` and pick the remote kernel.
2. Run `# setup`. It prints `Ready`.
3. Write your solution in `# m1` (more approaches go in `# m2`, `# m3`).
4. Run `# check`. It prints PASS or FAIL per test, a hint on each failure, and `ACCEPTED` when all pass.
5. Add one line to `knowledge_base_spark.md`, then commit with the message `check` printed.

Spark UI: `http://localhost:8080` -> **Running Applications** -> `problem_<id>`. Before opening another problem, restart or close the previous notebook's kernel: each one takes both cores.

Notebooks are plain local files. Nothing needs a `git pull` to run.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Kernel picker shows the server as unreachable | Run `.\codespace.cmd status`. If tunnels are not running, run `.\codespace.cmd up` again (it is safe to re-run) |
| After laptop sleep the notebook hangs | `.\codespace.cmd status`; the tunnels restart themselves within a few seconds. If not, `up` |
| `PATH_NOT_FOUND ... data/...` | Data is missing. On the Codespace: `ls data/song_listened \| wc -l` must print `731`. Otherwise `python generate_songs_data.py` |
| `LiveListenerBus is stopped` or a dead session | Restart the kernel and run the setup cell |
| Setup says another notebook holds the cluster | It names the app. Restart or close that notebook's kernel, then run setup again |
| `gh` says you are not logged in | `gh auth login --web --scopes codespace` |
| Spark app UI link doesn't open | Use `http://localhost:8080` -> Running Applications -> app name. If the app isn't listed, the session is dead: restart the kernel |

## What's in here

| Path | Purpose |
|---|---|
| `codespace.cmd` | `up` / `status` / `down` for the Codespace, cluster, Jupyter and tunnels |
| `CLAUDE.md` | Project rules for Claude: teaching method, notebook format, workflow |
| `LEARNING_PATH.md` | The problem list with progress checkboxes |
| `NOTES/` | Your notes per topic, the source of each problem |
| `problems/<TOPIC>/<EASY\|MEDIUM\|HARD>/` | One problem per notebook: statement, `# setup`, `# m1`, `# check` |
| `sparkcheck.py` | The grader: `start()` for setup, `check()` for PASS / FAIL |
| `knowledge_base_spark.md` | One learning per solved problem |
| `.devcontainer/devcontainer.json` | Codespaces environment: Python 3.11, Java 17, sshd, PySpark |
| `.devcontainer/start-cluster.sh` | Starts the master and 2 workers; logs in `/tmp/spark-logs/` |
| `.devcontainer/start-jupyter.sh` | Starts the Jupyter server on `localhost:8888` with a fixed token |
| `generate_songs_data.py` | Generates `data/songs.csv` (~100 MB) and `data/song_listened/` (~2.4 GB parquet, 731 `listen_date=` partitions) |

## Datasets

| File | Columns |
|---|---|
| `data/songs.csv` | `song_id`, `title`, `artist`, `album`, `genre`, `duration_sec`, `release_year` |
| `data/song_listened/listen_date=YYYY-MM-DD/` | `listen_id`, `user_id`, `song_id`, `listened_at`, `listen_duration_sec`, `device`, `country`, `session_id` (+ `listen_date` from the folder) |

`song_listened.song_id` references `songs.song_id`. Generated data is gitignored.
