"""Chest X-ray pneumonia dataset loading with patient-level anti-leakage splits."""

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image
from sklearn.model_selection import GroupShuffleSplit
from sklearn.utils.class_weight import compute_class_weight
import torch
from torch.utils.data import Dataset, Subset

from ai_engine.preprocessing.transforms import build_eval_transform, build_train_transform


CLASS_TO_IDX = {"normal": 0, "pneumonia": 1}
IDX_TO_CLASS = {0: "Normal", 1: "Pneumonia"}


def extract_patient_id(filename: str) -> str:
    """Extract patient ID from standard Kermany filenames (e.g., person123_bacteria_1.jpeg)."""
    stem = Path(filename).stem
    match = re.match(r"^(person\d+|IM-\d+|NORMAL2-IM-\d+)", stem, re.IGNORECASE)
    if match:
        return match.group(1).lower()
    return stem.split("_")[0].lower()


class ImageFolderChestXRayDataset(Dataset):
    """Dataset for directory-structured chest X-ray images (NORMAL/ and PNEUMONIA/)."""

    def __init__(self, samples: List[Tuple[Path, int, str]], transform=None):
        self.samples = samples
        self.transform = transform

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        path, label, _patient_id = self.samples[idx]
        image = Image.open(path).convert("RGB")
        if self.transform is not None:
            image = self.transform(image)
        return image, label


class MedMNISTChestXRayDataset(Dataset):
    """Wrapper around MedMNIST PneumoniaMNIST (size=224, CC BY 4.0) returning (tensor, int_label)."""

    def __init__(self, split: str, data_dir: Path, transform=None, download: bool = True):
        from medmnist import PneumoniaMNIST

        data_dir.mkdir(parents=True, exist_ok=True)
        self.inner = PneumoniaMNIST(
            split=split,
            size=224,
            root=str(data_dir),
            download=download,
        )
        self.transform = transform
        self.labels = self.inner.labels.squeeze().astype(int).tolist()

    def __len__(self) -> int:
        return len(self.inner)

    def __getitem__(self, idx: int):
        img, target = self.inner[idx]
        if not isinstance(img, Image.Image):
            img = Image.fromarray(img)
        img = img.convert("RGB")
        if self.transform is not None:
            img = self.transform(img)
        label = int(np.asarray(target).item())
        return img, label


def _scan_image_folder(root: Path) -> List[Tuple[Path, int, str]]:
    samples: List[Tuple[Path, int, str]] = []
    exts = {".png", ".jpg", ".jpeg"}
    for class_dir in root.iterdir():
        if not class_dir.is_dir():
            continue
        key = class_dir.name.strip().lower()
        if key not in CLASS_TO_IDX:
            continue
        label = CLASS_TO_IDX[key]
        for p in sorted(class_dir.rglob("*")):
            if p.is_file() and p.suffix.lower() in exts:
                samples.append((p, label, extract_patient_id(p.name)))
    return samples


def load_pneumonia_datasets(
    dataset_dir: Path,
    source: str = "auto",
    val_ratio: float = 0.12,
    test_ratio: float = 0.15,
    seed: int = 42,
    max_train_samples: Optional[int] = None,
) -> Tuple[Dataset, Dataset, Dataset, torch.Tensor, Dict[str, int]]:
    """
    Load train, val, and test datasets plus balanced class weights.

    Supports:
    - 'imagefolder' (when dataset_dir contains train/val/test or NORMAL/PNEUMONIA)
    - 'medmnist' (PneumoniaMNIST 224x224 derived from Kermany et al., CC BY 4.0)
    - 'auto' (prefers custom ImageFolder if present, else MedMNIST PneumoniaMNIST 224)
    """
    train_tf = build_train_transform("chest_xray")
    eval_tf = build_eval_transform("chest_xray")

    has_presplit_folder = (dataset_dir / "train").is_dir() and (dataset_dir / "test").is_dir()
    has_flat_folder = (dataset_dir / "NORMAL").is_dir() and (dataset_dir / "PNEUMONIA").is_dir()

    if source == "imagefolder" or (source == "auto" and (has_presplit_folder or has_flat_folder)):
        if has_presplit_folder:
            train_samples = _scan_image_folder(dataset_dir / "train")
            val_dir = dataset_dir / "val"
            if val_dir.is_dir():
                val_samples = _scan_image_folder(val_dir)
            else:
                splitter = GroupShuffleSplit(n_splits=1, test_size=val_ratio, random_state=seed)
                groups = [s[2] for s in train_samples]
                tr_idx, va_idx = next(splitter.split(train_samples, groups=groups))
                val_samples = [train_samples[i] for i in va_idx]
                train_samples = [train_samples[i] for i in tr_idx]
            test_samples = _scan_image_folder(dataset_dir / "test")
        else:
            all_samples = _scan_image_folder(dataset_dir)
            if not all_samples:
                raise FileNotFoundError(f"No chest X-ray images found in {dataset_dir}")
            groups = [s[2] for s in all_samples]
            splitter1 = GroupShuffleSplit(n_splits=1, test_size=test_ratio, random_state=seed)
            tv_idx, test_idx = next(splitter1.split(all_samples, groups=groups))
            tv_samples = [all_samples[i] for i in tv_idx]
            test_samples = [all_samples[i] for i in test_idx]

            tv_groups = [s[2] for s in tv_samples]
            adj_val_ratio = val_ratio / (1.0 - test_ratio)
            splitter2 = GroupShuffleSplit(n_splits=1, test_size=adj_val_ratio, random_state=seed)
            tr_idx, va_idx = next(splitter2.split(tv_samples, groups=tv_groups))
            train_samples = [tv_samples[i] for i in tr_idx]
            val_samples = [tv_samples[i] for i in va_idx]

        train_ds: Dataset = ImageFolderChestXRayDataset(train_samples, transform=train_tf)
        val_ds: Dataset = ImageFolderChestXRayDataset(val_samples, transform=eval_tf)
        test_ds: Dataset = ImageFolderChestXRayDataset(test_samples, transform=eval_tf)
        train_labels = [s[1] for s in train_samples]
        source_used = "imagefolder_patient_split"
    else:
        train_ds_full = MedMNISTChestXRayDataset("train", dataset_dir, transform=train_tf, download=True)
        val_ds = MedMNISTChestXRayDataset("val", dataset_dir, transform=eval_tf, download=True)
        test_ds = MedMNISTChestXRayDataset("test", dataset_dir, transform=eval_tf, download=True)
        train_labels = train_ds_full.labels
        train_ds = train_ds_full
        source_used = "pneumoniamnist_224"

    if max_train_samples is not None and max_train_samples < len(train_ds):
        rng = np.random.default_rng(seed)
        indices = rng.choice(len(train_ds), size=max_train_samples, replace=False).tolist()
        train_ds = Subset(train_ds, indices)
        train_labels = [train_labels[i] for i in indices]

    classes = np.array([0, 1])
    weights = compute_class_weight(
        class_weight="balanced",
        classes=classes,
        y=np.array(train_labels),
    )
    class_weights_tensor = torch.tensor(weights, dtype=torch.float32)

    stats = {
        "source": source_used,
        "train_count": len(train_ds),
        "val_count": len(val_ds),
        "test_count": len(test_ds),
        "train_normal": int(sum(1 for y in train_labels if y == 0)),
        "train_pneumonia": int(sum(1 for y in train_labels if y == 1)),
    }
    return train_ds, val_ds, test_ds, class_weights_tensor, stats
