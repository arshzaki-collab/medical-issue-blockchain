"""Modality-specific image preprocessing and augmentation pipelines."""

from torchvision import transforms

from ai_engine.registry import get_modality_config


def build_train_transform(modality_id: str = "chest_xray") -> transforms.Compose:
    cfg = get_modality_config(modality_id)
    return transforms.Compose(
        [
            transforms.Grayscale(num_output_channels=3),
            transforms.Resize((cfg.input_size, cfg.input_size)),
            transforms.RandomHorizontalFlip(p=0.5),
            transforms.RandomRotation(degrees=8),
            transforms.ColorJitter(brightness=0.1, contrast=0.1),
            transforms.ToTensor(),
            transforms.Normalize(mean=cfg.mean, std=cfg.std),
        ]
    )


def build_eval_transform(modality_id: str = "chest_xray") -> transforms.Compose:
    cfg = get_modality_config(modality_id)
    return transforms.Compose(
        [
            transforms.Grayscale(num_output_channels=3),
            transforms.Resize((cfg.input_size, cfg.input_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=cfg.mean, std=cfg.std),
        ]
    )
