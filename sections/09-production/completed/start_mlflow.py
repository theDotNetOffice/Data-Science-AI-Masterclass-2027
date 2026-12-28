"""Lecture 9.2: start MLflow, and leave it running in its own terminal:  python start_mlflow.py
Then open http://localhost:5000. Everything is saved in outputs/mlflow.db on your computer. Stop it with Ctrl + C.
"""
import os
import subprocess
import sys

from load_data import FOLDER

os.environ |= {"MLFLOW_DISABLE_TELEMETRY": "true",  # send no statistics to anybody
               "MLFLOW_SERVER_ENABLE_JOB_EXECUTION": "false"}  # we do not need the extra workers, and they take 500 MB
(FOLDER / "outputs").mkdir(exist_ok=True)
print("MLflow opens at http://localhost:5000 (stop with Ctrl + C)")
try:
    subprocess.run([sys.executable, "-m", "mlflow", "server", "--workers", "1", "--port", "5000",
                    "--backend-store-uri", "sqlite:///outputs/mlflow.db", "--default-artifact-root", "outputs/mlflow-files"], cwd=FOLDER)
except KeyboardInterrupt:
    print("Closed")
