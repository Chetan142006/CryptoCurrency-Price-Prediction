from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


class ExperimentTracker:
    """Simple experiment log writer for reproducible model runs."""

    def __init__(self, root_dir: str = "results/logs") -> None:
        self.root_dir = Path(root_dir)
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def log(self, experiment_id: str, payload: Dict[str, Any]) -> Path:
        path = self.root_dir / f"{experiment_id}.json"
        with path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, default=str)
        return path
