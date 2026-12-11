"""Run the Quick Robo study on Kaggle (standing order 8: no heavy sims or renders on the local PC).

  python kaggle_job.py run                 # push, wait, fetch into ../out/sim
  python kaggle_job.py run --args="--only quad --no-video"
  python kaggle_job.py run --cpu           # CPU kernel (videos via OSMesa) if the GPU quota is busy
  python kaggle_job.py run --cpu --tag reality --script reality.py --args="--jobs 4" --out ../out/reality
  python kaggle_job.py status | fetch

Pattern copied from the lab's quadruped runner. The dataset carries the sim sources and the kernel runs
study.py on them. Needs ~/.kaggle/kaggle.json. Everything stays private.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
USER = json.load(open(os.path.expanduser("~/.kaggle/kaggle.json")))["username"]
STAGE = os.path.join(HERE, ".stage")
SOURCES = ("params.py", "servo.py", "robots.py", "gaits.py", "study.py", "plots.py", "reality.py")


def names(tag):
    s = f"-{tag}" if tag else ""
    return f"{USER}/natlabs-quickrobo-sim{s}", f"{USER}/natlabs-quickrobo-study{s}"


def kaggle(*args, check=True, quiet=False):
    if not quiet:
        print("$ kaggle", " ".join(args), flush=True)
    r = subprocess.run(["kaggle", *args], capture_output=True, text=True)
    if not quiet:
        print(r.stdout.strip(), r.stderr.strip(), flush=True)
    if check and r.returncode:
        sys.exit(r.returncode)
    return r


def push(a):
    dataset, kernel = names(a.tag)
    ds, kn = os.path.join(STAGE, "dataset"), os.path.join(STAGE, "kernel")
    shutil.rmtree(STAGE, ignore_errors=True)
    os.makedirs(ds)
    os.makedirs(kn)
    for f in SOURCES:
        shutil.copy(os.path.join(HERE, f), ds)
    open(os.path.join(ds, "run_args.txt"), "w").write(a.args or "")
    open(os.path.join(ds, "script.txt"), "w").write(a.script)
    json.dump({"title": dataset.split("/")[1], "id": dataset, "licenses": [{"name": "other"}]},
              open(os.path.join(ds, "dataset-metadata.json"), "w"))
    if kaggle("datasets", "status", dataset, check=False, quiet=True).returncode == 0:
        kaggle("datasets", "version", "-p", ds, "-m", time.strftime("%Y-%m-%d %H:%M"))
    else:
        kaggle("datasets", "create", "-p", ds)
    for _ in range(36):                              # wait for the new version, or the kernel mounts the old one
        time.sleep(10)
        if "ready" in kaggle("datasets", "status", dataset, check=False, quiet=True).stdout.lower():
            break
    shutil.copy(os.path.join(HERE, "kaggle_run.py"), kn)
    json.dump({"id": kernel, "title": kernel.split("/")[1], "code_file": "kaggle_run.py", "language": "python",
               "kernel_type": "script", "is_private": True, "enable_gpu": not a.cpu, "enable_internet": True,
               "dataset_sources": [dataset], "competition_sources": [], "kernel_sources": []},
              open(os.path.join(kn, "kernel-metadata.json"), "w"))
    for i in range(40):                              # other lab kernels may hold the GPU / session quota
        r = kaggle("kernels", "push", "-p", kn, check=False)
        text = (r.stdout + r.stderr).lower()
        if r.returncode == 0 and "error" not in text:
            return
        print(f"push refused (try {i + 1}), retrying in 2 min", flush=True)
        time.sleep(120)
    sys.exit("kernel push kept failing")


def status(a, quiet=False):
    r = kaggle("kernels", "status", names(a.tag)[1], check=False, quiet=quiet)
    return (r.stdout + r.stderr).lower()


def out_dir(a):
    return os.path.abspath(a.out or os.path.join(HERE, "..", "out", "sim" + (f"-{a.tag}" if a.tag else "")))


def fetch(a):
    out = out_dir(a)
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        kaggle("kernels", "output", names(a.tag)[1], "-p", tmp, "--force")
        n = 0
        for root, _, files in os.walk(tmp):
            for f in files:
                shutil.copy(os.path.join(root, f), os.path.join(out, f))
                n += 1
    print(f"{n} files -> {out}")


def run(a):
    push(a)
    t0 = time.time()
    time.sleep(60)
    while time.time() - t0 < 2 * 3600:
        s = status(a, quiet=True)
        print(time.strftime("%H:%M:%S"), s.strip().split("\n")[-1], flush=True)
        if "complete" in s or "error" in s or "cancel" in s:
            break
        time.sleep(45)
    fetch(a)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("run", "push", "status", "fetch"))
    ap.add_argument("--tag", help="suffix for dataset / kernel / output folder")
    ap.add_argument("--args", help='extra study.py arguments; use the = form: --args="--only quad"')
    ap.add_argument("--out", help="fetch into this folder (default ../out/sim[-tag])")
    ap.add_argument("--cpu", action="store_true", help="CPU kernel when the GPU quota is busy")
    ap.add_argument("--script", default="study.py", help="study.py (default) or reality.py")
    a = ap.parse_args()
    {"run": run, "push": push, "status": status, "fetch": fetch}[a.cmd](a)
