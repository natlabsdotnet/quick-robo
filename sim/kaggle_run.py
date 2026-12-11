"""Kaggle kernel: install MuJoCo, run the Quick Robo study (or reality.py) on the dataset's sources, leave the results in
/kaggle/working (fetched by kaggle_job.py into out/sim). Videos render with EGL on a GPU kernel, or OSMesa
on a CPU kernel.
"""
import glob
import os
import subprocess
import sys

pip = [sys.executable, "-m", "pip", "install", "-q", "imageio-ffmpeg"]
if subprocess.run(pip + ["mujoco==3.17.0"]).returncode:      # the pinned version, or the newest wheel for this Python
    subprocess.run(pip + ["mujoco"], check=True)
gpu = subprocess.run("nvidia-smi", shell=True, capture_output=True).returncode == 0
if not gpu:
    subprocess.run("apt-get -qq update && apt-get -qq install -y libosmesa6", shell=True)
src = os.path.dirname(glob.glob("/kaggle/input/**/study.py", recursive=True)[0])
print("sim source:", src, sorted(os.listdir(src)), "cpus:", os.cpu_count(), "gpu:", gpu, flush=True)
args_file = os.path.join(src, "run_args.txt")
args = open(args_file).read().split() if os.path.exists(args_file) else []
script_file = os.path.join(src, "script.txt")
script = open(script_file).read().strip() if os.path.exists(script_file) else "study.py"
env = dict(os.environ, MUJOCO_GL="egl" if gpu else "osmesa", PYOPENGL_PLATFORM="egl" if gpu else "osmesa",
           PYTHONPATH=src)
subprocess.run([sys.executable, os.path.join(src, script), "--out", "/kaggle/working", *args],
               check=True, env=env, cwd="/kaggle/working")
