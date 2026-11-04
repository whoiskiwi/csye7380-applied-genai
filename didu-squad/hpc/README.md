# Running the experiments on the Explorer cluster

Local models are too slow on a laptop, so the experiments run on a GPU of the Northeastern Explorer
cluster. The code is unchanged: the job script starts Ollama on the GPU node (in an Apptainer container,
as Research Computing recommends) and then runs the experiment.

Limits of the course GPU partition `courses-gpu`: at most 8 hours per job, one job at a time, 12 GB of
memory.

The job script asks for a V100 (32 GB of GPU memory, `--gres=gpu:v100-sxm2:1`). The partition also has
12 GB P100s; they cannot hold the strong and the fast model at once, so Ollama would unload and reload a
model on every call, slow enough to exceed 8 hours. There are only two V100 nodes (d1004, d1011); when
both are busy the job waits in the queue. `sinfo -p courses-gpu -o '%N %G %t'` shows which one is free.

## Step 0: log in

`<user>` is your Northeastern user name:

```bash
ssh <user>@login.explorer.northeastern.edu
groups                      # the course group should be listed; if not, log out and in again
ls /courses                 # find the course folder name, e.g. CSYE7380.xxxxx
```

## Step 1: upload the project (on your Mac)

The rsync that ships with macOS (openrsync) does not work with the cluster, so pack the project with tar
and send it over ssh:

```bash
cd ~/Desktop/csye7380-applied-genai
COPYFILE_DISABLE=1 tar --no-xattrs -czf - --exclude .venv --exclude runs --exclude '__pycache__' didu-squad \
  | ssh <user>@login.explorer.northeastern.edu "tar xzf - -C /courses/<course folder>/students/<user>/"
```

If the `/courses/...` path does not exist, upload to your home directory instead (`-C ~/`).

`data/cache/llm/` holds the model answers recorded so far; upload it too, so that answers already
recorded for the same model are reused.

## Step 2: one-time setup (on the cluster login node)

```bash
cd /courses/<course folder>/students/<user>/didu-squad    # or ~/didu-squad
bash hpc/setup.sh
```

It installs uv, creates the Python environment, downloads the Ollama container and the models (all under
`/scratch/<user>/ers/`), and finally runs the tests.

Ollama is pinned to version 0.6.8: newer versions need NVIDIA driver 550 or later, the `courses-gpu`
nodes have driver 545, and a newer Ollama silently falls back to the CPU (over 5 minutes per answer). At
the start of a job the script checks that Ollama uses the GPU and times one short answer per model; if
anything is wrong, the job stops with an error.

Models must be downloaded on the login node: GPU compute nodes have no internet access, so the job only
reads models that are already downloaded and stops with an error if one is missing.

## Step 3: submit the experiment

```bash
sbatch hpc/run_mvp.sbatch configs/exp_round4.yaml   # final experiment (round 4)
squeue -u $USER                                     # job state (PD pending, R running)
tail -f hpc/logs/ers-mvp-<job id>.out               # progress
```

To check the pipeline first, run the mock version, which finishes in seconds:
`sbatch hpc/run_mvp.sbatch configs/exp_smoke.yaml`.

Models come in two tiers, both free open-source models. When the experiment config sets `model_fast` /
`model_strong`, those are used; otherwise a model can be swapped for one job, e.g.
`ERS_MODEL_STRONG=qwen2.5:7b sbatch --export=ALL hpc/run_mvp.sbatch`.

### Final experiment (round 4)

```bash
# one-time, on the login node: download the strong model (18.6 GB). The login node kills long processes,
# so the loop restarts the download, which resumes where it stopped
until uv run --no-sync python hpc/pull_models.py --dest /scratch/$USER/ers/ollama_models qwen3:30b-a3b-instruct-2507-q4_K_M; do sleep 3; done
sbatch hpc/run_mvp.sbatch configs/exp_round4.yaml
```

- `model_strong: qwen3:30b-a3b-instruct-2507-q4_K_M` in the config is used by Incident Assessment,
  Dispatch, Hospital Coordination and the commander, `model_fast: qwen2.5:3b` by the three hospitals.
  This model's chat template runs on Ollama 0.6.8; the default `qwen3:14b` and `qwen3:30b` templates need
  a newer Ollama.
- `parallel: 4`: four processes share one Ollama server, each takes every fourth seed; logs in
  `hpc/logs/round4-part<k>-<job id>.log`.
- `smoke:` runs one MA run (S5, seed 99) before the experiment and stops the job if the fallback rate is
  above 5 %, instead of wasting 8 hours.
- Seeds run in order and every run is saved when it finishes. Seeds not complete when the 8 hours end
  are left out of the analysis. At the end the job merges the parts and writes `runs/round4_results.md`
  and `runs/round4_losses.md`. If the job is stopped early, merge by hand on the login node with
  `PYTHONPATH=src uv run --no-sync python -m ers.eval.run_experiments --config configs/exp_round4.yaml --merge`;
  submitting the same command again skips finished runs and continues.

## Step 4: fetch the results (on your Mac)

```bash
cd ~/Desktop/csye7380-applied-genai/didu-squad
ssh <user>@login.explorer.northeastern.edu \
  "cd /courses/<course folder>/students/<user>/didu-squad && tar czf - runs data/cache/llm" | tar xzf -
PYTHONPATH=src uv run --no-sync streamlit run app/streamlit_app.py     # local replay
```

The result reports are in `runs/<experiment>_results.md` (round 4 also has `runs/round4_losses.md`).

## Notes

- `/scratch` is purged every 28 days, so it only holds the models and the container; results stay in the
  project folder.
- Cluster maintenance notices are on the Research Computing Status Updates page; check there first when
  a job behaves oddly.
- The job log contains the `nvidia-smi` output, showing which GPU the job got.
