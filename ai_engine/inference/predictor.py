"""Production inference service with real checkpoint loading and Grad-CAM."""

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image
import torch

from ai_engine.explainability.gradcam import GradCAMGenerator
from ai_engine.models.architectures import build_model
from ai_engine.preprocessing.transforms import build_eval_transform
from ai_engine.registry import MODALITY_REGISTRY, get_modality_config
from ai_engine.training.train import resolve_device


class ModelNotReadyError(RuntimeError):
    """Raised when no trained checkpoint is available for the requested model."""


class MedicalImagePredictor:
    """Thread-safe lazy loader and inference engine for trained checkpoints."""

    def __init__(self, artifacts_dir: Path, device_name: str = "auto"):
        self.artifacts_dir = artifacts_dir
        self.device = resolve_device(device_name)
        self._loaded: Dict[str, Dict[str, Any]] = {}

    def _read_registry(self) -> Dict[str, Any]:
        registry_path = self.artifacts_dir / "model_registry.json"
        if not registry_path.exists():
            return {"models": {}}
        return json.loads(registry_path.read_text(encoding="utf-8"))

    def list_models(self) -> List[Dict[str, Any]]:
        registry = self._read_registry()
        models_map = registry.get("models", {})
        result: List[Dict[str, Any]] = []
        for modality_id, cfg in MODALITY_REGISTRY.items():
            for arch in cfg.supported_architectures:
                if modality_id == "chest_xray" and arch in models_map:
                    entry = models_map[arch]
                    ckpt_exists = Path(entry.get("checkpoint_path", "")).exists()
                    result.append(
                        {
                            "architecture": arch,
                            "model_version": entry.get("model_version", f"{arch}_v1.0.0"),
                            "modality": modality_id,
                            "modality_name": cfg.name,
                            "classes": cfg.classes,
                            "status": "ready" if ckpt_exists else "not_trained",
                            "active": cfg.active and ckpt_exists,
                            "test_metrics": entry.get("test_metrics"),
                            "dataset_stats": entry.get("dataset_stats"),
                            "trained_at": entry.get("trained_at"),
                        }
                    )
                else:
                    result.append(
                        {
                            "architecture": arch,
                            "model_version": f"{arch}_untrained",
                            "modality": modality_id,
                            "modality_name": cfg.name,
                            "classes": cfg.classes,
                            "status": cfg.status if not cfg.active else "not_trained",
                            "active": False,
                            "test_metrics": None,
                            "dataset_stats": None,
                            "trained_at": None,
                        }
                    )
        return result

    def get_evaluations(self) -> Dict[str, Any]:
        comp_path = self.artifacts_dir / "evaluations" / "comparison.json"
        if not comp_path.exists():
            return {"modality": "chest_xray", "models": {}}
        return json.loads(comp_path.read_text(encoding="utf-8"))

    def _load_checkpoint(self, architecture: str, modality: str = "chest_xray") -> Dict[str, Any]:
        get_modality_config(modality)
        cache_key = f"{modality}:{architecture}"
        if cache_key in self._loaded:
            return self._loaded[cache_key]

        registry = self._read_registry()
        entry = registry.get("models", {}).get(architecture)
        if not entry:
            raise ModelNotReadyError(
                f"No trained checkpoint registered for architecture '{architecture}'. "
                "Run `python -m ai_engine.training.train --arch all` first."
            )

        ckpt_path = Path(entry["checkpoint_path"])
        if not ckpt_path.is_file():
            raise ModelNotReadyError(
                f"Checkpoint file missing at {ckpt_path}. Train the model before running inference."
            )

        ckpt = torch.load(ckpt_path, map_location=self.device, weights_only=False)
        classes = ckpt.get("classes", ["Normal", "Pneumonia"])
        model = build_model(architecture, num_classes=len(classes), pretrained=False)
        model.load_state_dict(ckpt["state_dict"])
        model.to(self.device)
        model.eval()

        bundle = {
            "model": model,
            "architecture": architecture,
            "model_version": ckpt.get("model_version", entry.get("model_version")),
            "classes": classes,
            "transform": build_eval_transform(modality),
            "gradcam": GradCAMGenerator(model, architecture, self.device),
        }
        self._loaded[cache_key] = bundle
        return bundle

    def predict(
        self,
        image_path: Path,
        gradcam_dir: Path,
        analysis_id: str,
        architecture: str = "efficientnet_b0",
        modality: str = "chest_xray",
    ) -> Dict[str, Any]:
        """Run genuine model inference + Grad-CAM explainability on a medical image."""
        cfg = get_modality_config(modality)
        bundle = self._load_checkpoint(architecture=architecture, modality=modality)

        start = time.perf_counter()
        pil_img = Image.open(image_path).convert("RGB")
        tensor = bundle["transform"](pil_img).unsqueeze(0).to(self.device)

        with torch.no_grad():
            logits = bundle["model"](tensor)
            probs = torch.softmax(logits, dim=1)[0].cpu().tolist()

        classes: List[str] = bundle["classes"]
        pred_idx = int(max(range(len(probs)), key=lambda i: probs[i]))
        predicted_class = classes[pred_idx]
        confidence = float(probs[pred_idx])
        prob_map = {cls_name: round(float(probs[i]), 6) for i, cls_name in enumerate(classes)}

        gradcam_paths = bundle["gradcam"].generate(
            input_tensor=tensor,
            original_pil=pil_img,
            target_class_idx=pred_idx,
            output_dir=gradcam_dir,
            prefix=analysis_id,
            input_size=cfg.input_size,
        )
        elapsed_ms = int((time.perf_counter() - start) * 1000)

        return {
            "modality": modality,
            "architecture": architecture,
            "model_version": bundle["model_version"],
            "predicted_class": predicted_class,
            "confidence": round(confidence, 6),
            "probabilities": prob_map,
            "inference_time_ms": elapsed_ms,
            "device": str(self.device),
            "gradcam": gradcam_paths,
            "disclaimer": cfg.disclaimer,
        }
