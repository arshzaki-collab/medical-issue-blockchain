"""Transfer-learning model builders and Grad-CAM target layer lookup."""

from typing import Tuple
import torch.nn as nn
from torchvision import models


SUPPORTED_ARCHITECTURES = ("resnet50", "efficientnet_b0")


def build_model(
    architecture: str,
    num_classes: int = 2,
    pretrained: bool = True,
    dropout: float = 0.3,
) -> nn.Module:
    arch = architecture.lower()
    if arch == "resnet50":
        weights = models.ResNet50_Weights.DEFAULT if pretrained else None
        model = models.resnet50(weights=weights)
        in_features = model.fc.in_features
        model.fc = nn.Sequential(
            nn.Dropout(p=dropout),
            nn.Linear(in_features, num_classes),
        )
        return model

    if arch == "efficientnet_b0":
        weights = models.EfficientNet_B0_Weights.DEFAULT if pretrained else None
        model = models.efficientnet_b0(weights=weights)
        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(
            nn.Dropout(p=dropout),
            nn.Linear(in_features, num_classes),
        )
        return model

    raise ValueError(
        f"Unsupported architecture '{architecture}'. Supported: {SUPPORTED_ARCHITECTURES}"
    )


def get_gradcam_target_layer(model: nn.Module, architecture: str) -> nn.Module:
    arch = architecture.lower()
    if arch == "resnet50":
        return model.layer4[-1]
    if arch == "efficientnet_b0":
        return model.features[-1]
    raise ValueError(f"Unsupported architecture for Grad-CAM: {architecture}")


def configure_trainable_layers(
    model: nn.Module,
    architecture: str,
    train_mode: str = "top_block",
) -> None:
    """Configure whether all layers or only the final convolutional block + head are trainable."""
    if train_mode == "full":
        for param in model.parameters():
            param.requires_grad = True
        return

    for param in model.parameters():
        param.requires_grad = False

    arch = architecture.lower()
    if arch == "resnet50":
        for module in (model.layer4, model.fc):
            for param in module.parameters():
                param.requires_grad = True
    elif arch == "efficientnet_b0":
        for module in (model.features[-2:], model.classifier):
            for param in module.parameters():
                param.requires_grad = True
    else:
        raise ValueError(f"Unsupported architecture: {architecture}")


def count_parameters(model: nn.Module) -> Tuple[int, int]:
    total = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return total, trainable
