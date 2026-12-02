"""Model evaluation metrics computation and comparison export."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
import torch
from torch.utils.data import DataLoader


def compute_classification_metrics(
    y_true: List[int],
    y_pred: List[int],
    y_prob_positive: List[float],
) -> Dict[str, Any]:
    """Compute genuine clinical screening classification metrics."""
    y_t = np.asarray(y_true, dtype=int)
    y_p = np.asarray(y_pred, dtype=int)
    y_s = np.asarray(y_prob_positive, dtype=float)

    cm = confusion_matrix(y_t, y_p, labels=[0, 1])
    tn, fp, fn, tp = [int(v) for v in cm.ravel()]

    sensitivity = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    roc_auc = float(roc_auc_score(y_t, y_s)) if len(np.unique(y_t)) > 1 else 0.0

    return {
        "accuracy": round(float(accuracy_score(y_t, y_p)), 4),
        "precision": round(float(precision_score(y_t, y_p, zero_division=0)), 4),
        "recall": round(float(recall_score(y_t, y_p, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_t, y_p, zero_division=0)), 4),
        "roc_auc": round(roc_auc, 4),
        "sensitivity": round(sensitivity, 4),
        "specificity": round(specificity, 4),
        "confusion_matrix": {
            "labels": ["Normal", "Pneumonia"],
            "matrix": [[tn, fp], [fn, tp]],
            "tn": tn,
            "fp": fp,
            "fn": fn,
            "tp": tp,
        },
        "support": {
            "total": int(len(y_t)),
            "normal": int(np.sum(y_t == 0)),
            "pneumonia": int(np.sum(y_t == 1)),
        },
    }


@torch.no_grad()
def evaluate_model_on_loader(
    model: torch.nn.Module,
    loader: DataLoader,
    device: torch.device,
) -> Dict[str, Any]:
    """Run inference over a PyTorch DataLoader and compute full metrics."""
    model.eval()
    y_true: List[int] = []
    y_pred: List[int] = []
    y_prob_pos: List[float] = []

    for images, labels in loader:
        images = images.to(device)
        logits = model(images)
        probs = torch.softmax(logits, dim=1)
        preds = torch.argmax(probs, dim=1)

        y_true.extend([int(x) for x in labels])
        y_pred.extend([int(x) for x in preds.cpu().tolist()])
        y_prob_pos.extend([float(x) for x in probs[:, 1].cpu().tolist()])

    return compute_classification_metrics(y_true, y_pred, y_prob_pos)


def save_evaluation_report(
    architecture: str,
    model_version: str,
    dataset_source: str,
    metrics: Dict[str, Any],
    artifacts_dir: Path,
) -> Path:
    eval_dir = artifacts_dir / "evaluations"
    eval_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "architecture": architecture,
        "model_version": model_version,
        "modality": "chest_xray",
        "dataset_source": dataset_source,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "metrics": metrics,
    }
    out_path = eval_dir / f"eval_{architecture}.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    _update_comparison_file(eval_dir)
    return out_path


def _update_comparison_file(eval_dir: Path) -> None:
    models_data: Dict[str, Any] = {}
    for eval_file in sorted(eval_dir.glob("eval_*.json")):
        payload = json.loads(eval_file.read_text(encoding="utf-8"))
        models_data[payload["architecture"]] = payload

    comparison = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "modality": "chest_xray",
        "models": models_data,
    }
    (eval_dir / "comparison.json").write_text(
        json.dumps(comparison, indent=2), encoding="utf-8"
    )
