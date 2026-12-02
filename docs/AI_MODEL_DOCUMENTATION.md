# AI Model Documentation — Chest X-Ray Pneumonia Classification & Grad-CAM

## 1. Dataset & Anti-Leakage Splitting

### Active Initial Dataset
- **Dataset**: MedMNIST `PneumoniaMNIST` (`size=224`, derived from Kermany et al., *Cell* 2018 Pediatric Chest X-Ray dataset, licensed under **CC BY 4.0**).
- **Classes**: `Normal` (`0`) vs `Pneumonia` (`1`).
- **Splits** (patient-separated in the upstream benchmark):
  - Training split: 4,708 images (1,600 sampled per run when `--max-train-samples 1600` is passed; inverse-frequency balanced `CrossEntropyLoss` weights applied).
  - Validation split: 524 images.
  - Held-out Test split: 624 images (234 Normal, 390 Pneumonia).

### Manual Dataset Installation (Full-Resolution Kermany / Custom ImageFolder)
To train on full-resolution Kermany Chest X-Ray images or another ImageFolder dataset without automatic large downloads:
1. Place images under `ai_engine/datasets/data/` in either:
   - `train/NORMAL`, `train/PNEUMONIA`, `val/NORMAL`, `val/PNEUMONIA`, `test/NORMAL`, `test/PNEUMONIA`, OR
   - `NORMAL/` and `PNEUMONIA/` (the loader automatically extracts patient identifiers via `extract_patient_id()` and uses `GroupShuffleSplit` so images from the same patient never appear across multiple splits).
2. Run:
   ```bash
   PYTHONPATH="." .venv/bin/python -m ai_engine.training.train --arch all --source imagefolder --epochs 5 --batch-size 32
   ```

## 2. Model Architectures & Training Configuration

1. **EfficientNet-B0** (`torchvision.models.efficientnet_b0`, ImageNet pretrained weights, `Dropout(0.3) + Linear(1280, 2)`).
2. **ResNet50** (`torchvision.models.resnet50`, ImageNet pretrained weights, `Dropout(0.3) + Linear(2048, 2)`).

Both models were trained for 3 epochs (`batch_size=64`, `AdamW`, `lr=5e-4`, `CosineAnnealingLR`, `train_mode=top_block` unfreezing the final convolutional stage and classifier head, class-weighted `CrossEntropyLoss`) on CPU.

## 3. Actual Held-Out Test Set Evaluation Metrics (624 Test Images)

Measured on `PneumoniaMNIST` 224×224 held-out test split (`ai_engine/artifacts/evaluations/comparison.json`):

| Metric | EfficientNet-B0 (`v1.0.0`) | ResNet50 (`v1.0.0`) |
| --- | ---: | ---: |
| **Accuracy** | **94.07%** | 87.66% |
| **Precision** | **94.91%** | 83.80% |
| **Recall / Sensitivity** | 95.64% | **99.49%** |
| **Specificity** | **91.45%** | 67.95% |
| **F1-Score** | **95.27%** | 90.97% |
| **ROC-AUC** | 97.38% | **98.22%** |
| **Confusion Matrix** (`[[TN, FP], [FN, TP]]`) | `[[214, 20], [17, 373]]` | `[[159, 75], [2, 388]]` |

## 4. Explainability (Grad-CAM)

For every inference request, `ai_engine/explainability/gradcam.py` attaches forward/backward hooks to the final convolutional block (`features[-1]` for EfficientNet-B0, `layer4[-1]` for ResNet50) and computes genuine gradient-weighted class activation maps saved as:
1. Original preprocessed input (`*_original.png`)
2. Jet saliency heatmap (`*_heatmap.png`)
3. Overlaid heatmap (`*_overlay.png`)

> **Clinical Safety Notice**: Grad-CAM heatmaps are spatial attribution explanations for model behavior, not proof of pathology.

## 5. Extensibility for Additional Modalities

`ai_engine/registry.py` defines independent modality slots (`chest_xray` active; `brain_mri` and `skin_lesion` marked `planned_not_trained`). Untrained modalities are strictly blocked at both the AI engine and API layers until dedicated datasets, training, and evaluations are completed.
