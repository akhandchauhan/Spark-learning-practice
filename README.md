# Spark Learning Practice

PySpark practice on a Spark standalone cluster with **1 driver + 2 executors** (1 core and 1g each), running in GitHub Codespaces.

## Start and stop (from the laptop)

```powershell
.\codespace.cmd up       # starts the Codespace, cluster, Jupyter and localhost tunnels
.\codespace.cmd status   # what is running
.\codespace.cmd down     # stops the tunnels and the Codespace
```

- Local VS Code kernel: **Select Kernel > Existing Jupyter Server >** the URL that `up` prints.
- Spark UI: `http://localhost:8080` > **Running Applications** > app name.
- One Spark app at a time: each takes both cores. Restart or close the previous notebook's kernel first.

## Datasets (generated on the Codespace, gitignored)

| Path | Columns |
|---|---|
| `data/songs.csv` | `song_id`, `title`, `artist`, `album`, `genre`, `duration_sec`, `release_year` |
| `data/song_listened/listen_date=YYYY-MM-DD/` | `listen_id`, `user_id`, `song_id`, `listened_at`, `listen_duration_sec`, `device`, `country`, `session_id` |

Regenerate with `python generate_songs_data.py` (731 `listen_date` partitions, 2024-01-01 to 2025-12-31).

## Files

| Path | Purpose |
|---|---|
| `NOTES/` | Personal notes per topic |
| `.devcontainer/` | Codespaces setup: Python 3.11, Java 17, PySpark, sshd; `start-cluster.sh`, `start-jupyter.sh` |
| `codespace.cmd` / `codespace.ps1` | `up` / `status` / `down` |
| `generate_songs_data.py` | Generates the datasets |
