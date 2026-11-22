"""PlantDoc AI — Model Evaluation Pipeline

Evaluates trained MobileNetV2 checkpoint on the held-out test split.
Generates:
- Global Accuracy, Precision, Recall, and F1 metrics (macro and weighted)
- Per-class classification report
- Formatted Confusion Matrix plot
- Markdown summary report
- Direct synchronization with the database's ModelVersion and ModelClassMetric tables
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import classification_report, confusion_matrix, precision_recall_fscore_support

from ml.config import (
    CLASS_NAMES,
    DEFAULT_MODEL_PATH,
    EVALUATION_DIR,
    MODEL_METADATA_PATH,
    NUM_CLASSES,
)
from ml.dataset import create_dataloaders, get_dataset_splits
from ml.model import MobileNetV2PlantDoc


def plot_confusion_matrix(cm: np.ndarray, class_names: list[str], save_path: Path) -> None:
    """Plot and save a high-resolution Confusion Matrix heatmap."""
    fig, ax = plt.subplots(figsize=(18, 16))

    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Greens)
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    # Abbreviate class names for clean axis labels
    short_labels = [c.replace("___", "\n").replace("_", " ") for c in class_names]

    ax.set(
        xticks=np.arange(len(class_names)),
        yticks=np.arange(len(class_names)),
        xticklabels=short_labels,
        yticklabels=short_labels,
        title="PlantDoc AI — MobileNetV2 Confusion Matrix (Test Split)",
        ylabel="True Botanical Condition",
        xlabel="Predicted Botanical Condition",
    )

    plt.setp(ax.get_xticklabels(), rotation=90, ha="right", rotation_mode="anchor", fontsize=7)
    plt.setp(ax.get_yticklabels(), fontsize=7)

    # Text annotations for non-zero values
    thresh = cm.max() / 2.0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            val = cm[i, j]
            if val > 0:
                ax.text(
                    j, i, format(val, "d"),
                    ha="center", va="center",
                    color="white" if val > thresh else "black",
                    fontsize=6,
                )

    fig.tight_layout()
    plt.savefig(str(save_path), dpi=250)
    plt.close()


def sync_metrics_to_db(metrics: Dict[str, Any], class_metrics: Dict[str, Any]) -> None:
    """Synchronize evaluation results into the database ModelVersion and ModelClassMetric tables."""
    try:
        from app.core.database import SessionLocal
        from app.models.model_version import ModelClassMetric, ModelVersion

        db = SessionLocal()
        try:
            # Check for existing active model version or create new
            model_ver = db.query(ModelVersion).filter(ModelVersion.version == "1.0.0").first()
            if not model_ver:
                model_ver = ModelVersion(
                    model_name="PlantDoc MobileNetV2 Vision Engine",
                    version="1.0.0",
                    architecture="MobileNetV2 (19 Inverted Residual Blocks)",
                    dataset="PlantDoc Standardized Agricultural Leaf Dataset (33 classes)",
                    description="MobileNetV2 transfer learning with upper layer fine-tuning and Grad-CAM explainability.",
                    is_active=True,
                )
                db.add(model_ver)
                db.flush()

            model_ver.accuracy = float(metrics["accuracy"])
            model_ver.precision_score = float(metrics["precision_weighted"])
            model_ver.recall = float(metrics["recall_weighted"])
            model_ver.f1 = float(metrics["f1_weighted"])
            model_ver.num_classes = NUM_CLASSES
            model_ver.training_samples = metrics.get("total_test_samples", 0)
            model_ver.training_date = datetime.now(timezone.utc)

            # Clear and replace class metrics
            db.query(ModelClassMetric).filter(ModelClassMetric.model_version_id == model_ver.id).delete()
            for cls_name, cls_data in class_metrics.items():
                if cls_name in ["accuracy", "macro avg", "weighted avg"]:
                    continue
                cm_record = ModelClassMetric(
                    model_version_id=model_ver.id,
                    class_name=cls_name,
                    precision_val=float(cls_data["precision"]),
                    recall_val=float(cls_data["recall"]),
                    f1_val=float(cls_data["f1-score"]),
                    support=int(cls_data["support"]),
                )
                db.add(cm_record)

            db.commit()
            print("  • Database records synchronized successfully (ModelVersion & ModelClassMetric).")
        except Exception as e:
            db.rollback()
            print(f"  • Note: Database synchronization skipped ({e}).")
        finally:
            db.close()
    except Exception as e:
        print(f"  • Note: Database not available for sync ({e}).")


def run_evaluation(
    model_path: Path = DEFAULT_MODEL_PATH,
    data_dir: str | None = None,
) -> Dict[str, Any]:
    """Execute complete model evaluation on test split."""
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("\n" + "=" * 60)
    print("PLANTDOC AI — MOBILENETV2 EVALUATION PIPELINE")
    print("=" * 60)
    print(f"Model Checkpoint: {model_path}")
    print(f"Device:           {device}")
    print("=" * 60 + "\n")

    # 1. Load test data
    print("[1/4] Loading test dataset split...")
    train_ds, val_ds, test_ds = get_dataset_splits(data_dir=data_dir)
    _, _, test_loader = create_dataloaders(train_ds, val_ds, test_ds, batch_size=16)
    print(f"  • Evaluated samples: {len(test_ds)}")

    # 2. Load trained model
    print("\n[2/4] Loading trained MobileNetV2 checkpoint...")
    model, metadata = MobileNetV2PlantDoc.load_checkpoint(model_path, device=device)
    model.eval()

    # 3. Inference loop
    print("\n[3/4] Running inference over test dataset...")
    all_preds: list[int] = []
    all_labels: list[int] = []
    all_probs: list[list[float]] = []

    with torch.no_grad():
        for images, labels in test_loader:
            images = images.to(device)
            outputs = model(images)
            probs = F.softmax(outputs, dim=1)
            preds = torch.argmax(probs, dim=1)

            all_preds.extend(preds.cpu().numpy().tolist())
            all_labels.extend(labels.numpy().tolist())
            all_probs.extend(probs.cpu().numpy().tolist())

    y_true = np.array(all_labels)
    y_pred = np.array(all_preds)

    # Compute metrics
    accuracy = float(np.mean(y_true == y_pred))
    p_macro, r_macro, f1_macro, _ = precision_recall_fscore_support(
        y_true, y_pred, average="macro", zero_division=0
    )
    p_weighted, r_weighted, f1_weighted, _ = precision_recall_fscore_support(
        y_true, y_pred, average="weighted", zero_division=0
    )

    report_dict = classification_report(
        y_true,
        y_pred,
        target_names=CLASS_NAMES,
        output_dict=True,
        zero_division=0,
    )
    report_text = classification_report(
        y_true,
        y_pred,
        target_names=CLASS_NAMES,
        zero_division=0,
    )

    cm = confusion_matrix(y_true, y_pred, labels=list(range(NUM_CLASSES)))

    metrics = {
        "accuracy": round(accuracy, 4),
        "precision_macro": round(float(p_macro), 4),
        "recall_macro": round(float(r_macro), 4),
        "f1_macro": round(float(f1_macro), 4),
        "precision_weighted": round(float(p_weighted), 4),
        "recall_weighted": round(float(r_weighted), 4),
        "f1_weighted": round(float(f1_weighted), 4),
        "total_test_samples": len(y_true),
        "evaluation_timestamp": datetime.now(timezone.utc).isoformat(),
        "checkpoint_evaluated": str(model_path.name),
    }

    # 4. Save artifacts
    print("\n[4/4] Generating evaluation reports and plots...")
    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)

    cm_path = EVALUATION_DIR / "confusion_matrix.png"
    plot_confusion_matrix(cm, CLASS_NAMES, cm_path)
    print(f"  • Confusion Matrix saved: {cm_path}")

    metrics_json_path = EVALUATION_DIR / "metrics.json"
    with open(metrics_json_path, "w", encoding="utf-8") as f:
        json.dump({"summary": metrics, "per_class": report_dict}, f, indent=2)
    print(f"  • Metrics JSON saved:     {metrics_json_path}")

    report_md_path = EVALUATION_DIR / "evaluation_report.md"
    with open(report_md_path, "w", encoding="utf-8") as f:
        f.write("# PlantDoc AI — MobileNetV2 Evaluation Report\n\n")
        f.write(f"- **Accuracy**: {accuracy*100:.2f}%\n")
        f.write(f"- **Weighted F1 Score**: {f1_weighted*100:.2f}%\n")
        f.write(f"- **Macro F1 Score**: {f1_macro*100:.2f}%\n")
        f.write(f"- **Evaluated Checkpoint**: `{model_path.name}`\n")
        f.write(f"- **Test Samples**: {len(y_true)}\n\n")
        f.write("## Per-Class Classification Report\n\n```\n")
        f.write(report_text)
        f.write("\n```\n")
    print(f"  • Evaluation Report saved:{report_md_path}")

    # Synchronize to Database
    sync_metrics_to_db(metrics, report_dict)

    # Print summary
    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)
    print(f"Overall Accuracy:       {accuracy*100:6.2f}%")
    print(f"Weighted Precision:     {p_weighted*100:6.2f}%")
    print(f"Weighted Recall:        {r_weighted*100:6.2f}%")
    print(f"Weighted F1 Score:      {f1_weighted*100:6.2f}%")
    print(f"Macro F1 Score:         {f1_macro*100:6.2f}%")
    print("=" * 60 + "\n")

    return metrics


def main():
    parser = argparse.ArgumentParser(description="Evaluate MobileNetV2 on test split")
    parser.add_argument("--model-path", type=str, default=str(DEFAULT_MODEL_PATH), help="Path to checkpoint")
    parser.add_argument("--data-dir", type=str, default=None, help="Dataset directory")
    args = parser.parse_args()

    run_evaluation(model_path=Path(args.model_path), data_dir=args.data_dir)


if __name__ == "__main__":
    main()
