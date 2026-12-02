"""Genuine Grad-CAM explainability generator using PyTorch activation & gradient hooks."""

from pathlib import Path
from typing import Dict, Optional, Tuple

import cv2
import numpy as np
from PIL import Image
import torch
import torch.nn as nn
import torch.nn.functional as F

from ai_engine.models.architectures import get_gradcam_target_layer


class GradCAMGenerator:
    """Computes Grad-CAM heatmaps and produces original, heatmap, and overlay PNGs."""

    def __init__(self, model: nn.Module, architecture: str, device: torch.device):
        self.model = model
        self.architecture = architecture
        self.device = device
        self.target_layer = get_gradcam_target_layer(model, architecture)
        self._activations: Optional[torch.Tensor] = None
        self._gradients: Optional[torch.Tensor] = None

    def generate(
        self,
        input_tensor: torch.Tensor,
        original_pil: Image.Image,
        target_class_idx: int,
        output_dir: Path,
        prefix: str,
        input_size: int = 224,
        alpha: float = 0.42,
    ) -> Dict[str, str]:
        """Run forward/backward pass and save original, heatmap, and overlay images."""
        output_dir.mkdir(parents=True, exist_ok=True)
        self.model.eval()
        self._activations = None
        self._gradients = None

        def forward_hook(_module, _inp, out):
            self._activations = out.detach()
            if out.requires_grad:
                out.register_hook(self._save_grad)

        handle = self.target_layer.register_forward_hook(forward_hook)
        try:
            tensor = input_tensor.to(self.device)
            if not tensor.requires_grad:
                tensor = tensor.clone().detach().requires_grad_(True)

            self.model.zero_grad(set_to_none=True)
            logits = self.model(tensor)
            score = logits[0, target_class_idx]
            score.backward()

            if self._activations is None or self._gradients is None:
                raise RuntimeError("Grad-CAM hooks failed to capture activations/gradients")

            weights = self._gradients.mean(dim=(2, 3), keepdim=True)
            cam = (weights * self._activations).sum(dim=1, keepdim=True)
            cam = F.relu(cam)
            cam = cam.squeeze().cpu().numpy()

            cam_min, cam_max = float(cam.min()), float(cam.max())
            if cam_max - cam_min > 1e-8:
                cam = (cam - cam_min) / (cam_max - cam_min)
            else:
                cam = np.zeros_like(cam)

            cam_resized = cv2.resize(cam, (input_size, input_size), interpolation=cv2.INTER_CUBIC)
            cam_uint8 = np.uint8(np.clip(cam_resized * 255.0, 0, 255))
            heatmap_bgr = cv2.applyColorMap(cam_uint8, cv2.COLORMAP_JET)
            heatmap_rgb = cv2.cvtColor(heatmap_bgr, cv2.COLOR_BGR2RGB)

            orig_resized = original_pil.convert("RGB").resize(
                (input_size, input_size), Image.Resampling.BILINEAR
            )
            orig_np = np.array(orig_resized, dtype=np.uint8)
            overlay_np = np.uint8(
                np.clip((1.0 - alpha) * orig_np + alpha * heatmap_rgb, 0, 255)
            )

            orig_path = output_dir / f"{prefix}_original.png"
            heat_path = output_dir / f"{prefix}_heatmap.png"
            overlay_path = output_dir / f"{prefix}_overlay.png"

            Image.fromarray(orig_np).save(orig_path)
            Image.fromarray(heatmap_rgb).save(heat_path)
            Image.fromarray(overlay_np).save(overlay_path)

            return {
                "original_path": str(orig_path),
                "heatmap_path": str(heat_path),
                "overlay_path": str(overlay_path),
            }
        finally:
            handle.remove()

    def _save_grad(self, grad: torch.Tensor) -> None:
        self._gradients = grad.detach()
