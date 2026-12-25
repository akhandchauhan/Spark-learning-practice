# Spark Learning Practice

Interview-prep practice for the "Ultimate Guide To Apache Spark Performance Tuning" playlist. Work is done in GitHub Codespaces on a standalone cluster (1 driver + 2 executors, 1 core and 1g each). Local machine is only for editing and pushing.

## Layout
- `practice/NN_topic.ipynb`: one task notebook per topic, in the order of `LEARNING_PATH.md`
- `LEARNING_PATH.md`: roadmap with progress checkboxes. Tick a box only when the user says the notebook is done.
- `.claude/plans/`: saved plans
- `generate_songs_data.py`: creates `data/songs.csv` and `data/song_listened/` (gitignored, 731 `listen_date=` partitions)
- `.devcontainer/`: Codespaces setup and `start-cluster.sh`. Don't change the cluster config without being asked.

## Practice notebook rules
- Notebooks hold only: a title, one setup cell, and tasks. No intro, no "theory is done", no rules section, no self-check, no sign-off, no explanations of why a setting is set. Instructions to Claude go in this file, never in a notebook.
- Each task is exactly: a heading with difficulty, a one-line goal, short bullet steps only if needed, a `Verify` checklist, one `Interview` question, then ONE blank code cell.
- One topic per notebook, taken from its file in `NOTES/`. Stay on that topic.
- 4 to 6 tasks, easy to hard. Each task builds on the previous one and teaches something new beyond the notes. The last task is a design problem that combines earlier concepts.
- Before writing, check the Spark best practices online and test every `Verify` claim on the Codespace (`gh codespace ssh`).
- No solutions, no code in task cells, no outputs saved. Hints only as the name of the knob or UI tab to look at.
- Keep wording short. If a sentence can be cut, cut it.
- Default data: `songs` (1.43M rows) and a one-month slice of `song_listened` (`listen_date` 2025-12-01 to 2025-12-31, ~2.2M rows). Executors have 1g, so avoid the full table unless a task needs it.
- Notebooks live in `practice/` and the kernel's cwd is `practice/`, so every data and warehouse path in the setup cell must be built from `ROOT = os.path.abspath("..")`, never relative to cwd.
- Setup cell uses the standalone master `spark://localhost:7077`, `spark.cores.max=2`, and prints the executor count (3 expected).
- The cluster has 2 cores and each notebook's app asks for both (`spark.cores.max=2`). Stop the previous notebook's session (restart or close its kernel) before running another, or the new app waits for cores.
- Spark UI: only port 8080 needs forwarding. The master runs with `spark.ui.reverseProxy=true`, so the app UI is at 8080 -> Running Applications -> app name. Never tell the user to forward 4040 or use the `internal.cloudapp.net` link.

## Workflow
- Build the next notebook only when the user asks. Match the playlist order if the user shares it (YouTube pages can't be fetched).
- Git identity for this repo: `akhandchauhan` / `coderasdhero@gmail.com`. Branch `main`. Commit and push when the user asks; the user then runs `git pull` in the Codespace.
- Can't run Spark locally. Test on the Codespace over SSH, and validate notebooks as JSON with no outputs.
