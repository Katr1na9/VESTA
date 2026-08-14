from __future__ import annotations

import hashlib
import json
import os
import platform
import random
import subprocess
import sys
from pathlib import Path


def run(argv: list[str]) -> dict[str, object]:
    proc = subprocess.run(argv, text=True, capture_output=True, check=False)
    return {
        "argv": argv,
        "exit_code": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    import cairocffi
    import chardet
    import gensim
    import graphviz
    import igraph
    import matplotlib
    import networkx
    import nltk
    import numpy
    import pandas
    import psycopg2
    import scipy
    import sklearn
    import torch
    import torch_geometric
    import torchaudio
    import torchvision
    import wandb
    import xxhash
    import yacs

    service_start = run(["service", "postgresql", "start"])
    postgres_ready = run(["pg_isready"])
    postgres_version = run(
        ["runuser", "-u", "postgres", "--", "psql", "-Atqc", "SELECT version();"]
    )
    java8 = run(["/usr/lib/jvm/java-8-openjdk-amd64/bin/java", "-version"])

    cuda_available = torch.cuda.is_available()
    allocation: dict[str, object]
    try:
        value = torch.ones((1024, 1024), device="cuda")
        allocation = {
            "status": "PASS",
            "device": str(value.device),
            "sum": value.sum().item(),
            "device_name": torch.cuda.get_device_name(0),
        }
    except Exception as exc:  # readiness evidence must preserve an honest failure
        allocation = {"status": "UNSATISFIED", "error": repr(exc)}

    def seeded_sample() -> dict[str, object]:
        random.seed(4)
        numpy.random.seed(4)
        torch.manual_seed(4)
        if cuda_available:
            torch.cuda.manual_seed_all(4)
        return {
            "python": [random.random() for _ in range(3)],
            "numpy": numpy.random.rand(3).tolist(),
            "torch": torch.rand(3).tolist(),
        }

    seed_first = seeded_sample()
    seed_second = seeded_sample()

    repo = Path("/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero")
    orthrus = repo / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
    cadets = repo / "09-experiments/external/CADETS_E3"
    checkpoint = repo / "09-experiments/external/ORTHRUS_CHECKPOINTS/CADETS_E3.pkl"
    orthrus_entry = orthrus / "src/orthrus.py"
    orthrus_source = orthrus_entry.read_text(encoding="utf-8")
    readme = (orthrus / "README.md").read_text(encoding="utf-8")
    checkpoint_actual = sha256(checkpoint) if checkpoint.is_file() else None

    versions = {
        "python": platform.python_version(),
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "scikit_learn": sklearn.__version__,
        "networkx": networkx.__version__,
        "xxhash": xxhash.VERSION,
        "graphviz": graphviz.__version__,
        "matplotlib": matplotlib.__version__,
        "wandb": wandb.__version__,
        "chardet": chardet.__version__,
        "nltk": nltk.__version__,
        "igraph": igraph.__version__,
        "cairocffi": cairocffi.__version__,
        "gensim": gensim.__version__,
        "pandas": pandas.__version__,
        "yacs": yacs.__version__ if hasattr(yacs, "__version__") else "UNKNOWN",
        "psycopg2": psycopg2.__version__,
        "torch": torch.__version__,
        "torchvision": torchvision.__version__,
        "torchaudio": torchaudio.__version__,
        "torch_geometric": torch_geometric.__version__,
    }
    result = {
        "probe_context": {
            "target_side": True,
            "distro": "Ubuntu-22.04",
            "uid": os.getuid(),
            "python_executable": sys.executable,
            "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
            "uname": platform.uname()._asdict(),
        },
        "os_release": Path("/etc/os-release").read_text(encoding="utf-8"),
        "java8": java8,
        "postgresql": {
            "service_start": service_start,
            "ready": postgres_ready,
            "version": postgres_version,
        },
        "versions": versions,
        "cuda": {
            "torch_compiled_cuda": torch.version.cuda,
            "available": cuda_available,
            "device_count": torch.cuda.device_count(),
            "allocation": allocation,
            "dxg_present": Path("/dev/dxg").exists(),
            "wsl_libcuda_present": Path("/usr/lib/wsl/lib/libcuda.so.1").is_file(),
        },
        "seed_policy": {
            "registered_seed": 4,
            "pythonhashseed_required": "0",
            "pythonhashseed_observed": os.environ.get("PYTHONHASHSEED"),
            "orthus_source_sets_python_numpy_torch_and_cuda": all(
                marker in orthrus_source
                for marker in ("random.seed(seed)", "np.random.seed(seed)", "torch.manual_seed(seed)", "torch.cuda.manual_seed_all(seed)")
            ),
            "readme_cadets_command_registered": "PYTHONHASHSEED=0 python src/orthrus.py CADETS_E3" in readme and "--seed=4" in readme,
            "sample_1": seed_first,
            "sample_2": seed_second,
            "deterministic_replay": seed_first == seed_second,
        },
        "assets": {
            "orthrus_directory": str(orthrus),
            "orthrus_reachable": orthrus.is_dir(),
            "cadets_e3_directory": str(cadets),
            "cadets_e3_reachable": cadets.is_dir(),
            "cadets_files_maxdepth_2": sum(1 for p in cadets.glob("**/*") if p.is_file() and len(p.relative_to(cadets).parts) <= 2),
            "a6_checkpoint": str(checkpoint),
            "a6_reachable": checkpoint.is_file(),
            "a6_expected_sha256": "71aef0763e4da9b77ef503c40e1eb617e4387ab5767ea4bf8379745f8936e419",
            "a6_target_sha256": checkpoint_actual,
            "a6_sha_match": checkpoint_actual == "71aef0763e4da9b77ef503c40e1eb617e4387ab5767ea4bf8379745f8936e419",
            "a6_deserialized": False,
            "a6_executed": False,
        },
    }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
