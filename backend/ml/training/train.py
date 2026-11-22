"""PlantDoc AI — MobileNetV2 Training Pipeline

Executes two-phase transfer learning and fine-tuning:
Phase 1: Frozen MobileNetV2 backbone, training replacement classification head.
Phase 2: Fine-tuning upper feature layers (blocks 14-18) with cosine annealed learning rate.
Tracks per-epoch loss and accuracy, checkpoints the best model, and exports training curves.
"""

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import CosineAnnealingLR

from ml.config import (
    BATCH_SIZE,
    CHECKPOINT_DIR,
    CLASS_NAMES,
    CLASS_NAMES_PATH,
    DEFAULT_MODEL_PATH,
    EVALUATION_DIR,
    LABEL_SMOOTHING,
    MODEL_METADATA_PATH,
    NUM_CLASSES,
    PHASE1_EPOCHS,
    PHASE1_LR,
    PHASE2_EPOCHS,
    PHASE2_LR,
    WEIGHT_DECAY,
)
from ml.dataset import create_dataloaders, get_dataset_splits
from ml.model import build_model


def train_one_epoch(
    model: nn.Module,
    loader: torch.utils.data.DataLoader,
    criterion: nn.Module,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
) -> Tuple[float, float]:
    """Train model for a single epoch."""
    model.train()
    running_loss = 0.0
    correct = 0
    total = 0

    for images, labels in loader:
        images = images.to(device)
        labels = labels.to(device)

        optimizer.zero_grad()
        outputs = model(images)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()

        running_loss += loss.item() * images.size(0)
        _, preds = torch.max(outputs, 1)
        correct += torch.sum(preds == labels.data).item()
        total += labels.size(0)

    epoch_loss = running_loss / max(total, 1)
    epoch_acc = correct / max(total, 1)
    return epoch_loss, epoch_acc


def evaluate_one_epoch(
    model: nn.Module,
    loader: torch.utils.data.DataLoader,
    criterion: nn.Module,
    device: torch.device,
) -> Tuple[float, float]:
    """Evaluate model on validation or test split."""
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0

    with torch.no_grad():
        for images, labels in loader:
            images = images.to(device)
            labels = labels.to(device)

            outputs = model(images)
            loss = criterion(outputs, labels)

            running_loss += loss.item() * images.size(0)
            _, preds = torch.max(outputs, 1)
            correct += torch.sum(preds == labels.data).item()
            total += labels.size(0)

    epoch_loss = running_loss / max(total, 1)
    epoch_acc = correct / max(total, 1)
    return epoch_loss, epoch_acc


def plot_training_curves(history: Dict[str, List[float]], save_path: Path) -> None:
    """Plot and save training and validation loss/accuracy curves."""
    epochs = range(1, len(history["train_loss"]) + 1)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # Loss Curve
    ax1.plot(epochs, history["train_loss"], "o-", label="Train Loss", color="#2563eb")
    ax1.plot(epochs, history["val_loss"], "s-", label="Val Loss", color="#dc2626")
    ax1.set_title("Cross-Entropy Loss (with Label Smoothing)")
    ax1.set_xlabel("Epoch")
    ax1.set_ylabel("Loss")
    ax1.grid(True, linestyle="--", alpha=0.6)
    ax1.legend()

    # Accuracy Curve
    ax2.plot(epochs, [a * 100 for a in history["train_acc"]], "o-", label="Train Acc", color="#16a34a")
    ax2.plot(epochs, [a * 100 for a in history["val_acc"]], "s-", label="Val Acc", color="#d97706")
    ax2.set_title("Top-1 Accuracy (%)")
    ax2.set_xlabel("Epoch")
    ax2.set_ylabel("Accuracy (%)")
    ax2.grid(True, linestyle="--", alpha=0.6)
    ax2.legend()

    plt.tight_layout()
    plt.savefig(str(save_path), dpi=200)
    plt.close()


def run_training(
    data_dir: str | None = None,
    phase1_epochs: int = PHASE1_EPOCHS,
    phase2_epochs: int = PHASE2_EPOCHS,
    phase1_lr: float = PHASE1_LR,
    phase2_lr: float = PHASE2_LR,
    batch_size: int = BATCH_SIZE,
    output_model_path: Path = DEFAULT_MODEL_PATH,
) -> Dict[str, any]:
    """Execute complete two-phase MobileNetV2 training."""
    start_time = time.time()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    print("\n" + "=" * 60)
    print("PLANTDOC AI — MOBILENETV2 TRAINING PIPELINE")
    print("=" * 60)
    print(f"Device:           {device}")
    print(f"Target Classes:   {NUM_CLASSES} classes across 7 crops")
    print(f"Batch Size:       {batch_size}")
    print(f"Phase 1 Epochs:   {phase1_epochs} (Head only, lr={phase1_lr})")
    print(f"Phase 2 Epochs:   {phase2_epochs} (Fine-tuning, lr={phase2_lr})")
    print("=" * 60 + "\n")

    # 1. Dataset splits
    print("[1/5] Loading and splitting dataset...")
    train_ds, val_ds, test_ds = get_dataset_splits(data_dir=data_dir)
    train_loader, val_loader, test_loader = create_dataloaders(
        train_ds, val_ds, test_ds, batch_size=batch_size
    )
    print(f"  • Training samples:   {len(train_ds)}")
    print(f"  • Validation samples: {len(val_ds)}")
    print(f"  • Test samples:       {len(test_ds)}")

    # 2. Build Model
    print("\n[2/5] Building MobileNetV2 with pretrained ImageNet weights...")
    model = build_model(pretrained=True, num_classes=NUM_CLASSES)
    model.to(device)
    params = model.count_parameters()
    print(f"  • Total parameters:     {params['total_parameters']:,}")

    criterion = nn.CrossEntropyLoss(label_smoothing=LABEL_SMOOTHING)

    history: Dict[str, List[float]] = {
        "train_loss": [],
        "train_acc": [],
        "val_loss": [],
        "val_acc": [],
    }

    best_val_acc = 0.0
    best_epoch = 0

    # 3. Phase 1: Train Head Only
    print("\n[3/5] Starting Phase 1: Transfer Learning (Frozen Backbone)...")
    model.freeze_backbone()
    optimizer_p1 = AdamW(
        filter(lambda p: p.requires_grad, model.parameters()),
        lr=phase1_lr,
        weight_decay=WEIGHT_DECAY,
    )

    for epoch in range(1, phase1_epochs + 1):
        ep_start = time.time()
        tr_loss, tr_acc = train_one_epoch(model, train_loader, criterion, optimizer_p1, device)
        val_loss, val_acc = evaluate_one_epoch(model, val_loader, criterion, device)
        duration = time.time() - ep_start

        history["train_loss"].append(round(tr_loss, 4))
        history["train_acc"].append(round(tr_acc, 4))
        history["val_loss"].append(round(val_loss, 4))
        history["val_acc"].append(round(val_acc, 4))

        print(
            f"  Phase 1 - Epoch {epoch:2d}/{phase1_epochs} | "
            f"Train Loss: {tr_loss:.4f} | Train Acc: {tr_acc*100:5.1f}% | "
            f"Val Loss: {val_loss:.4f} | Val Acc: {val_acc*100:5.1f}% | "
            f"Time: {duration:.1f}s"
        )

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_epoch = epoch
            model.save_checkpoint(
                output_model_path,
                epoch=epoch,
                val_acc=val_acc,
                metadata={"phase": 1, "architecture": "MobileNetV2"},
            )

    # 4. Phase 2: Fine-Tuning
    print("\n[4/5] Starting Phase 2: Fine-Tuning (Upper Residual Blocks)...")
    model.unfreeze_upper_layers(from_layer=14)
    optimizer_p2 = AdamW(
        filter(lambda p: p.requires_grad, model.parameters()),
        lr=phase2_lr,
        weight_decay=WEIGHT_DECAY,
    )
    scheduler_p2 = CosineAnnealingLR(optimizer_p2, T_max=phase2_epochs, eta_min=1e-6)

    for epoch in range(1, phase2_epochs + 1):
        global_epoch = phase1_epochs + epoch
        ep_start = time.time()
        tr_loss, tr_acc = train_one_epoch(model, train_loader, criterion, optimizer_p2, device)
        val_loss, val_acc = evaluate_one_epoch(model, val_loader, criterion, device)
        scheduler_p2.step()
        duration = time.time() - ep_start

        history["train_loss"].append(round(tr_loss, 4))
        history["train_acc"].append(round(tr_acc, 4))
        history["val_loss"].append(round(val_loss, 4))
        history["val_acc"].append(round(val_acc, 4))

        print(
            f"  Phase 2 - Epoch {epoch:2d}/{phase2_epochs} (Total {global_epoch:2d}) | "
            f"Train Loss: {tr_loss:.4f} | Train Acc: {tr_acc*100:5.1f}% | "
            f"Val Loss: {val_loss:.4f} | Val Acc: {val_acc*100:5.1f}% | "
            f"Time: {duration:.1f}s"
        )

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_epoch = global_epoch
            model.save_checkpoint(
                output_model_path,
                epoch=global_epoch,
                val_acc=val_acc,
                metadata={"phase": 2, "architecture": "MobileNetV2"},
            )

    # 5. Export metadata and training curves
    print("\n[5/5] Exporting metadata and visual artifacts...")
    curves_path = EVALUATION_DIR / "training_curves.png"
    plot_training_curves(history, curves_path)
    print(f"  • Training curves saved: {curves_path}")

    # Save class names JSON
    with open(CLASS_NAMES_PATH, "w", encoding="utf-8") as f:
        json.dump(CLASS_NAMES, f, indent=2)
    print(f"  • Class names saved:     {CLASS_NAMES_PATH}")

    # Save Model Version JSON
    model_version_meta = {
        "model_name": "PlantDoc MobileNetV2 Vision Engine",
        "version": "1.0.0",
        "architecture": "MobileNetV2 (Inverted Residuals + Custom Classifier)",
        "framework": f"PyTorch {torch.__version__}",
        "target_layer": "features[18]",
        "num_classes": NUM_CLASSES,
        "input_resolution": "224x224 RGB",
        "normalization": {"mean": [0.485, 0.456, 0.406], "std": [0.229, 0.224, 0.225]},
        "best_epoch": best_epoch,
        "best_val_accuracy": round(best_val_acc, 4),
        "total_parameters": params["total_parameters"],
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "checkpoint_file": str(output_model_path.name),
        "dataset": "PlantDoc Standardized Agricultural Leaf Dataset (33 classes across 7 crops)",
    }

    with open(MODEL_METADATA_PATH, "w", encoding="utf-8") as f:
        json.dump(model_version_meta, f, indent=2)
    print(f"  • Model metadata saved:  {MODEL_METADATA_PATH}")

    total_time = time.time() - start_time
    print("\n" + "=" * 60)
    print("TRAINING COMPLETE")
    print(f"Best Validation Accuracy: {best_val_acc*100:.2f}% (Epoch {best_epoch})")
    print(f"Model Checkpoint:        {output_model_path}")
    print(f"Total Training Duration: {total_time/60:.1f} minutes")
    print("=" * 60 + "\n")

    return model_version_meta


def main():
    parser = argparse.ArgumentParser(description="Train MobileNetV2 on PlantDoc dataset")
    parser.add_argument("--data-dir", type=str, default=None, help="Path to dataset directory")
    parser.add_argument("--phase1-epochs", type=int, default=PHASE1_EPOCHS, help="Phase 1 epochs")
    parser.add_argument("--phase2-epochs", type=int, default=PHASE2_EPOCHS, help="Phase 2 epochs")
    parser.add_argument("--phase1-lr", type=float, default=PHASE1_LR, help="Phase 1 learning rate")
    parser.add_argument("--phase2-lr", type=float, default=PHASE2_LR, help="Phase 2 learning rate")
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE, help="Batch size")
    args = parser.parse_args()

    run_training(
        data_dir=args.data_dir,
        phase1_epochs=args.phase1_epochs,
        phase2_epochs=args.phase2_epochs,
        phase1_lr=args.phase1_lr,
        phase2_lr=args.phase2_lr,
        batch_size=args.batch_size,
    )


if __name__ == "__main__":
    main()
