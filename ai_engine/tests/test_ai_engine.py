"""Unit tests for AI Engine registry, metrics, Grad-CAM, and model-not-ready behavior."""

from pathlib import Path
import numpy as np
from PIL import Image
import pytest
import torch

from ai_engine.evaluation.evaluate import compute_classification_metrics
from ai_engine.explainability.gradcam import GradCAMGenerator
from ai_engine.inference.predictor import MedicalImagePredictor, ModelNotReadyError
from ai_engine.models.architectures import build_model
from ai_engine.registry import get_modality_config


def test_modality_registry_blocks_untrained_modalities():
    cfg = get_modality_config("chest_xray")
    assert cfg.active is True
    assert cfg.classes == ["Normal", "Pneumonia"]

    with pytest.raises(RuntimeError):
        get_modality_config("brain_mri")


def test_metrics_computation_exact_values():
    y_true = [0, 0, 1, 1]
    y_pred = [0, 1, 1, 1]
    y_prob = [0.1, 0.6, 0.8, 0.9]
    metrics = compute_classification_metrics(y_true, y_pred, y_prob)
    assert metrics["accuracy"] == 0.75
    assert metrics["sensitivity"] == 1.0
    assert metrics["specificity"] == 0.5
    assert metrics["confusion_matrix"]["matrix"] == [[1, 1], [0, 2]]


def test_predictor_raises_model_not_ready_when_no_checkpoint(tmp_path: Path):
    predictor = MedicalImagePredictor(artifacts_dir=tmp_path, device_name="cpu")
    img_path = tmp_path / "dummy.png"
    Image.new("RGB", (224, 224), color=(128, 128, 128)).save(img_path)
    with pytest.raises(ModelNotReadyError):
        predictor.predict(
            image_path=img_path,
            gradcam_dir=tmp_path / "gc",
            analysis_id="test-1",
            architecture="efficientnet_b0",
        )


def test_gradcam_generates_three_outputs(tmp_path: Path):
    model = build_model("efficientnet_b0", num_classes=2, pretrained=False)
    gen = GradCAMGenerator(model, "efficientnet_b0", torch.device("cpu"))
    x = torch.randn(1, 3, 224, 224)
    pil = Image.fromarray(np.full((224, 224, 3), 120, dtype=np.uint8))
    paths = gen.generate(x, pil, target_class_idx=1, output_dir=tmp_path, prefix="gc1")
    assert Path(paths["original_path"]).is_file()
    assert Path(paths["heatmap_path"]).is_file()
    assert Path(paths["overlay_path"]).is_file()
