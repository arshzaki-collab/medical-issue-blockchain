"""Training and validation pipeline for Chest X-Ray ResNet50 and EfficientNet-B0."""

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from ai_engine.datasets.pneumonia_dataset import load_pneumonia_datasets
from ai_engine.evaluation.evaluate import (
    evaluate_model_on_loader,
    save_evaluation_report,
)
from ai_engine.models.architectures import (
    SUPPORTED_ARCHITECTURES,
    build_model,
    configure_trainable_layers,
    count_parameters,
)


def resolve_device(requested: str = "auto") -> torch.device:
    if requested != "auto":
        return torch.device(requested)
    if torch.cuda.is_available():
        return torch.device("cuda")
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def update_model_registry(artifacts_dir: Path, entry: Dict[str, Any]) -> None:
    registry_path = artifacts_dir / "model_registry.json"
    if registry_path.exists():
        data = json.loads(registry_path.read_text(encoding="utf-8"))
    else:
        data = {"models": {}}

    data["models"][entry["architecture"]] = entry
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    registry_path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def train_and_evaluate(
    architecture: str,
    dataset_dir: Path,
    artifacts_dir: Path,
    epochs: int = 3,
    batch_size: int = 32,
    lr: float = 3e-4,
    source: str = "auto",
    device_name: str = "auto",
    max_train_samples: Optional[int] = None,
    train_mode: str = "top_block",
    version_tag: str = "1.0.0",
    seed: int = 42,
) -> Dict[str, Any]:
    """Train a model on chest X-ray data, checkpoint the best weights, and evaluate on test split."""
    if architecture not in SUPPORTED_ARCHITECTURES:
        raise ValueError(f"Unsupported architecture: {architecture}")

    torch.manual_seed(seed)
    device = resolve_device(device_name)

    train_ds, val_ds, test_ds, class_weights, dataset_stats = load_pneumonia_datasets(
        dataset_dir=dataset_dir,
        source=source,
        seed=seed,
        max_train_samples=max_train_samples,
    )

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False, num_workers=0)

    model = build_model(architecture, num_classes=2, pretrained=True).to(device)
    configure_trainable_layers(model, architecture, train_mode=train_mode)
    total_params, trainable_params = count_parameters(model)

    criterion = nn.CrossEntropyLoss(weight=class_weights.to(device))
    trainable_only = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(trainable_only, lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(1, epochs))

    checkpoints_dir = artifacts_dir / "checkpoints"
    checkpoints_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = checkpoints_dir / f"{architecture}_chest_xray_v{version_tag}.pt"
    model_version = f"{architecture}_v{version_tag}"

    history: List[Dict[str, Any]] = []
    best_val_score = -1.0
    start_time = time.time()

    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        seen = 0
        for images, labels in train_loader:
            images = images.to(device)
            labels = labels.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(images)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()
            running_loss += float(loss.item()) * images.size(0)
            seen += images.size(0)

        scheduler.step()
        train_loss = running_loss / max(1, seen)
        val_metrics = evaluate_model_on_loader(model, val_loader, device)
        val_score = 0.5 * val_metrics["roc_auc"] + 0.5 * val_metrics["f1_score"]

        epoch_record = {
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "val_accuracy": val_metrics["accuracy"],
            "val_f1_score": val_metrics["f1_score"],
            "val_roc_auc": val_metrics["roc_auc"],
            "val_sensitivity": val_metrics["sensitivity"],
            "val_specificity": val_metrics["specificity"],
        }
        history.append(epoch_record)
        print(
            f"[{architecture}] Epoch {epoch}/{epochs} | "
            f"loss={train_loss:.4f} | val_acc={val_metrics['accuracy']:.4f} | "
            f"val_f1={val_metrics['f1_score']:.4f} | val_auc={val_metrics['roc_auc']:.4f}"
        )

        if val_score >= best_val_score:
            best_val_score = val_score
            torch.save(
                {
                    "architecture": architecture,
                    "model_version": model_version,
                    "modality": "chest_xray",
                    "classes": ["Normal", "Pneumonia"],
                    "state_dict": model.state_dict(),
                    "val_metrics": val_metrics,
                    "dataset_source": dataset_stats["source"],
                    "saved_at": datetime.now(timezone.utc).isoformat(),
                },
                ckpt_path,
            )

    # Load best checkpoint before test evaluation
    best_ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    model.load_state_dict(best_ckpt["state_dict"])
    test_metrics = evaluate_model_on_loader(model, test_loader, device)
    elapsed_sec = round(time.time() - start_time, 2)

    eval_path = save_evaluation_report(
        architecture=architecture,
        model_version=model_version,
        dataset_source=dataset_stats["source"],
        metrics=test_metrics,
        artifacts_dir=artifacts_dir,
    )

    history_path = artifacts_dir / "evaluations" / f"training_history_{architecture}.json"
    history_path.write_text(json.dumps(history, indent=2), encoding="utf-8")

    registry_entry = {
        "architecture": architecture,
        "model_version": model_version,
        "modality": "chest_xray",
        "classes": ["Normal", "Pneumonia"],
        "checkpoint_path": str(ckpt_path),
        "evaluation_path": str(eval_path),
        "history_path": str(history_path),
        "dataset_stats": dataset_stats,
        "total_parameters": total_params,
        "trainable_parameters": trainable_params,
        "epochs_trained": epochs,
        "training_seconds": elapsed_sec,
        "test_metrics": test_metrics,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "status": "ready",
    }
    update_model_registry(artifacts_dir, registry_entry)
    print(f"[{architecture}] Test Metrics: {json.dumps(test_metrics)}")
    return registry_entry


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Chest X-Ray Pneumonia Classifier")
    parser.add_argument(
        "--arch",
        choices=list(SUPPORTED_ARCHITECTURES) + ["all"],
        default="all",
        help="Model architecture to train",
    )
    parser.add_argument("--dataset-dir", type=Path, default=Path("ai_engine/datasets/data"))
    parser.add_argument("--artifacts-dir", type=Path, default=Path("ai_engine/artifacts"))
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--source", choices=["auto", "medmnist", "imagefolder"], default="auto")
    parser.add_argument("--device", default="auto")
    parser.add_argument("--max-train-samples", type=int, default=None)
    parser.add_argument("--train-mode", choices=["top_block", "full"], default="top_block")
    parser.add_argument("--version", default="1.0.0")
    args = parser.parse_args()

    archs = list(SUPPORTED_ARCHITECTURES) if args.arch == "all" else [args.arch]
    for arch in archs:
        train_and_evaluate(
            architecture=arch,
            dataset_dir=args.dataset_dir,
            artifacts_dir=args.artifacts_dir,
            epochs=args.epochs,
            batch_size=args.batch_size,
            lr=args.lr,
            source=args.source,
            device_name=args.device,
            max_train_samples=args.max_train_samples,
            train_mode=args.train_mode,
            version_tag=args.version,
        )


if __name__ == "__main__":
    main()
