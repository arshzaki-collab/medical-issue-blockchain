"""Modality registry defining supported and planned medical imaging pipelines."""

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class ModalityConfig:
    id: str
    name: str
    description: str
    classes: List[str]
    input_size: int
    mean: List[float]
    std: List[float]
    supported_architectures: List[str]
    active: bool
    status: str
    disclaimer: str = (
        "ACADEMIC RESEARCH PROTOTYPE ONLY. Not a clinically validated diagnostic device. "
        "Predictions and Grad-CAM heatmaps are decision-support explanations, not medical diagnoses."
    )
    metadata: Dict[str, str] = field(default_factory=dict)


MODALITY_REGISTRY: Dict[str, ModalityConfig] = {
    "chest_xray": ModalityConfig(
        id="chest_xray",
        name="Chest X-Ray (Pneumonia Screening)",
        description="Binary thoracic radiograph classification: Normal vs Pneumonia.",
        classes=["Normal", "Pneumonia"],
        input_size=224,
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225],
        supported_architectures=["efficientnet_b0", "resnet50"],
        active=True,
        status="active",
        metadata={
            "dataset": "Kermany et al. Pediatric Chest X-Ray / PneumoniaMNIST (224x224, CC BY 4.0)",
            "positive_class": "Pneumonia",
        },
    ),
    "brain_mri": ModalityConfig(
        id="brain_mri",
        name="Brain MRI (Tumor Classification)",
        description="Future extensible modality — requires dedicated labeled MRI dataset and validation.",
        classes=["No Tumor", "Glioma", "Meningioma", "Pituitary"],
        input_size=224,
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225],
        supported_architectures=["efficientnet_b0", "resnet50"],
        active=False,
        status="planned_not_trained",
    ),
    "skin_lesion": ModalityConfig(
        id="skin_lesion",
        name="Dermoscopy (Skin Lesion Classification)",
        description="Future extensible modality — requires dedicated ISIC/HAM10000 dataset and validation.",
        classes=["Benign", "Malignant"],
        input_size=224,
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225],
        supported_architectures=["efficientnet_b0", "resnet50"],
        active=False,
        status="planned_not_trained",
    ),
}


def get_modality_config(modality_id: str) -> ModalityConfig:
    if modality_id not in MODALITY_REGISTRY:
        raise ValueError(f"Unknown imaging modality: {modality_id}")
    cfg = MODALITY_REGISTRY[modality_id]
    if not cfg.active:
        raise RuntimeError(
            f"Modality '{modality_id}' is not active (status={cfg.status}). "
            "Only chest_xray is trained and activated."
        )
    return cfg
