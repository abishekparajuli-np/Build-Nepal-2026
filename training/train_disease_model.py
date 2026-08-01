"""
FarmWatch - Crop Disease Classification Training Script
======================================================

This module implements transfer learning using MobileNetV3-Small on the PlantVillage dataset
containing 54,303 leaf images across 38 crop disease classes and 14 species.

Training Strategy:
- Stage 1: Freeze MobileNetV3 backbone, train linear classifier head (default 5 epochs, LR=1e-3).
- Stage 2: Unfreeze backbone, fine-tune entire network (default 15 epochs, LR=1e-4 with CosineAnnealingLR).

Features:
- Full PlantVillage 38-class mapping definition.
- Data augmentation (Resize, RandomHorizontalFlip, RandomRotation, ColorJitter, Normalization).
- Validation accuracy monitoring and best model checkpoint serialization.
- Flexible CLI interface supporting customizable hyperparameters and dataset locations.
"""

import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any

import torch
import torch.nn as nn
from torch.optim import AdamW, Optimizer
from torch.optim.lr_scheduler import CosineAnnealingLR, _LRScheduler
from torch.utils.data import DataLoader, Dataset, random_split
import torchvision
from torchvision import datasets, transforms
from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights

# Setup structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger: logging.Logger = logging.getLogger("FarmWatch.TrainDiseaseModel")

# Complete PlantVillage dataset 38 classes across 14 crop species
PLANT_CLASSES: List[str] = [
    'Apple___Apple_scab',
    'Apple___Black_rot',
    'Apple___Cedar_apple_rust',
    'Apple___healthy',
    'Blueberry___healthy',
    'Cherry___Powdery_mildew',
    'Cherry___healthy',
    'Corn___Cercospora_leaf_spot',
    'Corn___Common_rust',
    'Corn___Northern_Leaf_Blight',
    'Corn___healthy',
    'Grape___Black_rot',
    'Grape___Esca',
    'Grape___Leaf_blight',
    'Grape___healthy',
    'Orange___Haunglongbing',
    'Peach___Bacterial_spot',
    'Peach___healthy',
    'Pepper___Bacterial_spot',
    'Pepper___healthy',
    'Potato___Early_blight',
    'Potato___Late_blight',
    'Potato___healthy',
    'Raspberry___healthy',
    'Soybean___healthy',
    'Squash___Powdery_mildew',
    'Strawberry___Leaf_scorch',
    'Strawberry___healthy',
    'Tomato___Bacterial_spot',
    'Tomato___Early_blight',
    'Tomato___Late_blight',
    'Tomato___Leaf_Mold',
    'Tomato___Septoria_leaf_spot',
    'Tomato___Spider_mites',
    'Tomato___Target_Spot',
    'Tomato___Yellow_Leaf_Curl_Virus',
    'Tomato___mosaic_virus',
    'Tomato___healthy'
]


def get_data_transforms() -> Tuple[transforms.Compose, transforms.Compose]:
    """
    Construct image transformations for training and validation.

    Returns:
        Tuple[transforms.Compose, transforms.Compose]: (train_transforms, val_transforms)
    """
    # ImageNet normalization statistics
    mean: List[float] = [0.485, 0.456, 0.406]
    std: List[float] = [0.229, 0.224, 0.225]

    train_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(degrees=15),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std)
    ])

    val_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std)
    ])

    return train_transform, val_transform


def build_model(num_classes: int = 38, pretrained: bool = True) -> nn.Module:
    """
    Build MobileNetV3-Small backbone with a custom linear classification head.

    Args:
        num_classes (int): Number of target disease classes (default: 38).
        pretrained (bool): Whether to initialize backbone with ImageNet pretrained weights.

    Returns:
        nn.Module: Configured PyTorch neural network model.
    """
    logger.info("Initializing MobileNetV3-Small model (pretrained=%s, num_classes=%d)...", pretrained, num_classes)
    
    if pretrained:
        try:
            weights = MobileNet_V3_Small_Weights.DEFAULT
            model = mobilenet_v3_small(weights=weights)
        except Exception as err:
            logger.warning("Could not load MobileNetV3 weights enum (%s), falling back to pretrained=True", err)
            model = mobilenet_v3_small(pretrained=True)
    else:
        model = mobilenet_v3_small(weights=None)

    # Replace classifier head for target classes count
    in_features: int = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_features=in_features, out_features=num_classes)

    return model


def freeze_backbone(model: nn.Module) -> None:
    """
    Freeze parameters in the feature extractor backbone, leaving classifier trainable.

    Args:
        model (nn.Module): MobileNetV3 model instance.
    """
    logger.info("Freezing feature extractor backbone parameters...")
    for param in model.features.parameters():
        param.requires_grad = False
    
    # Ensure classifier parameters remain trainable
    for param in model.classifier.parameters():
        param.requires_grad = True


def unfreeze_backbone(model: nn.Module) -> None:
    """
    Unfreeze all parameters in the model for full fine-tuning.

    Args:
        model (nn.Module): MobileNetV3 model instance.
    """
    logger.info("Unfreezing all model parameters for full fine-tuning...")
    for param in model.parameters():
        param.requires_grad = True


def load_datasets(
    data_dir: str, 
    val_split: float = 0.2
) -> Tuple[Dataset, Dataset, List[str]]:
    """
    Load dataset from specified directory, handling structured train/val folders or auto-splitting.

    Args:
        data_dir (str): Path to root dataset directory.
        val_split (float): Split ratio for validation set if subfolders do not exist.

    Returns:
        Tuple[Dataset, Dataset, List[str]]: (train_dataset, val_dataset, class_names)
    """
    data_path = Path(data_dir)
    if not data_path.exists():
        raise FileNotFoundError(f"Dataset path '{data_dir}' does not exist.")

    train_transform, val_transform = get_data_transforms()

    train_subdir = data_path / "train"
    val_subdir = data_path / "val"

    if train_subdir.exists() and val_subdir.exists():
        logger.info("Detected structured dataset with 'train/' and 'val/' subdirectories.")
        train_dataset = datasets.ImageFolder(root=str(train_subdir), transform=train_transform)
        val_dataset = datasets.ImageFolder(root=str(val_subdir), transform=val_transform)
        class_names = train_dataset.classes
    else:
        logger.info("Loading dataset from single directory and splitting (val_split=%.2f)...", val_split)
        full_dataset = datasets.ImageFolder(root=str(data_path), transform=train_transform)
        class_names = full_dataset.classes
        
        total_size = len(full_dataset)
        val_size = int(total_size * val_split)
        train_size = total_size - val_size

        generator = torch.Generator().manual_seed(42)
        train_ds, val_ds = random_split(full_dataset, [train_size, val_size], generator=generator)
        
        # Override transforms for validation split wrapped dataset
        val_ds.dataset.transform = val_transform
        train_dataset, val_dataset = train_ds, val_ds

    logger.info("Dataset loaded successfully: Train samples=%d, Val samples=%d, Classes=%d", 
                len(train_dataset), len(val_dataset), len(class_names))
    return train_dataset, val_dataset, class_names


def train_one_epoch(
    model: nn.Module,
    dataloader: DataLoader,
    criterion: nn.Module,
    optimizer: Optimizer,
    device: torch.device,
    epoch: int,
    stage_name: str
) -> Tuple[float, float]:
    """
    Execute one training epoch.

    Args:
        model (nn.Module): PyTorch model.
        dataloader (DataLoader): Training data loader.
        criterion (nn.Module): Loss function.
        optimizer (Optimizer): Optimizer.
        device (torch.device): Compute device (cpu, cuda, mps).
        epoch (int): Current epoch number.
        stage_name (str): Label for current training stage.

    Returns:
        Tuple[float, float]: (average_loss, accuracy_percentage)
    """
    model.train()
    running_loss = 0.0
    correct_predictions = 0
    total_samples = 0
    start_time = time.time()

    for batch_idx, (images, targets) in enumerate(dataloader):
        images = images.to(device, non_blocking=True)
        targets = targets.to(device, non_blocking=True)

        optimizer.zero_grad()
        outputs = model(images)
        loss = criterion(outputs, targets)
        loss.backward()
        optimizer.step()

        running_loss += loss.item() * images.size(0)
        _, preds = torch.max(outputs, 1)
        correct_predictions += torch.sum(preds == targets.data).item()
        total_samples += images.size(0)

        if (batch_idx + 1) % 50 == 0 or (batch_idx + 1) == len(dataloader):
            current_loss = running_loss / total_samples
            current_acc = (correct_predictions / total_samples) * 100.0
            logger.info("[%s Epoch %d] Batch %d/%d - Loss: %.4f, Acc: %.2f%%", 
                        stage_name, epoch, batch_idx + 1, len(dataloader), current_loss, current_acc)

    epoch_loss = running_loss / total_samples if total_samples > 0 else 0.0
    epoch_acc = (correct_predictions / total_samples) * 100.0 if total_samples > 0 else 0.0
    elapsed_sec = time.time() - start_time

    logger.info("[%s Epoch %d Summary] Train Loss: %.4f, Train Acc: %.2f%% (Duration: %.1fs)", 
                stage_name, epoch, epoch_loss, epoch_acc, elapsed_sec)
    return epoch_loss, epoch_acc


def validate(
    model: nn.Module,
    dataloader: DataLoader,
    criterion: nn.Module,
    device: torch.device
) -> Tuple[float, float]:
    """
    Execute validation loop over evaluation dataset.

    Args:
        model (nn.Module): PyTorch model.
        dataloader (DataLoader): Validation data loader.
        criterion (nn.Module): Loss function.
        device (torch.device): Compute device.

    Returns:
        Tuple[float, float]: (val_loss, val_accuracy_percentage)
    """
    model.eval()
    running_loss = 0.0
    correct_predictions = 0
    total_samples = 0

    with torch.no_grad():
        for images, targets in dataloader:
            images = images.to(device, non_blocking=True)
            targets = targets.to(device, non_blocking=True)

            outputs = model(images)
            loss = criterion(outputs, targets)

            running_loss += loss.item() * images.size(0)
            _, preds = torch.max(outputs, 1)
            correct_predictions += torch.sum(preds == targets.data).item()
            total_samples += images.size(0)

    val_loss = running_loss / total_samples if total_samples > 0 else 0.0
    val_acc = (correct_predictions / total_samples) * 100.0 if total_samples > 0 else 0.0

    logger.info("[Validation] Val Loss: %.4f, Val Acc: %.2f%%", val_loss, val_acc)
    return val_loss, val_acc


def save_checkpoint(
    model: nn.Module,
    optimizer: Optimizer,
    epoch: int,
    val_acc: float,
    class_names: List[str],
    output_path: Path
) -> None:
    """
    Save PyTorch checkpoint containing model state, optimizer state, and class labels.

    Args:
        model (nn.Module): Model to serialize.
        optimizer (Optimizer): Current optimizer.
        epoch (int): Completed epoch number.
        val_acc (float): Validation accuracy score.
        class_names (List[str]): List of class names.
        output_path (Path): File path to save checkpoint.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    checkpoint = {
        'epoch': epoch,
        'model_architecture': 'mobilenet_v3_small',
        'state_dict': model.state_dict(),
        'optimizer_state': optimizer.state_dict(),
        'val_accuracy': val_acc,
        'class_names': class_names,
        'num_classes': len(class_names),
        'timestamp': time.strftime("%Y-%m-%d %H:%M:%S")
    }
    torch.save(checkpoint, output_path)
    logger.info("Saved best model checkpoint to '%s' (Val Acc: %.2f%%)", output_path, val_acc)

    # Save class mapping metadata JSON
    meta_path = output_path.parent / "class_mapping.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({
            "classes": class_names,
            "num_classes": len(class_names),
            "val_accuracy": val_acc
        }, f, indent=2)


def main() -> None:
    """Parse CLI arguments and execute model training workflow."""
    parser = argparse.ArgumentParser(description="FarmWatch MobileNetV3-Small Plant Disease Classifier Trainer")
    parser.add_argument("--data_dir", type=str, required=True, help="Path to PlantVillage dataset folder")
    parser.add_argument("--epochs", type=int, default=20, help="Total training epochs (stage 1 + stage 2, default: 20)")
    parser.add_argument("--stage1_epochs", type=int, default=5, help="Stage 1 frozen backbone epochs (default: 5)")
    parser.add_argument("--batch_size", type=int, default=32, help="Batch size for training and evaluation (default: 32)")
    parser.add_argument("--lr", type=float, default=1e-3, help="Stage 1 initial learning rate (default: 1e-3)")
    parser.add_argument("--fine_tune_lr", type=float, default=1e-4, help="Stage 2 fine-tuning learning rate (default: 1e-4)")
    parser.add_argument("--output_dir", type=str, default="checkpoints", help="Output directory for checkpoints")
    parser.add_argument("--num_workers", type=int, default=4, help="Data loader worker threads (default: 4)")
    
    args = parser.parse_args()

    # Determine compute device
    if torch.cuda.is_available():
        device = torch.device("cuda")
    elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        device = torch.device("mps")
    else:
        device = torch.device("cpu")
    logger.info("Selected compute device: %s", device)

    # Load dataset
    try:
        train_dataset, val_dataset, class_names = load_datasets(args.data_dir)
    except FileNotFoundError as err:
        logger.error("Dataset loading failed: %s", err)
        sys.exit(1)

    train_loader = DataLoader(
        train_dataset, 
        batch_size=args.batch_size, 
        shuffle=True, 
        num_workers=args.num_workers,
        pin_memory=True if device.type == "cuda" else False
    )
    val_loader = DataLoader(
        val_dataset, 
        batch_size=args.batch_size, 
        shuffle=False, 
        num_workers=args.num_workers,
        pin_memory=True if device.type == "cuda" else False
    )

    # Construct model & criterion
    model = build_model(num_classes=len(class_names), pretrained=True).to(device)
    criterion = nn.CrossEntropyLoss()

    output_dir = Path(args.output_dir)
    best_checkpoint_path = output_dir / "best_disease_model.pth"
    best_val_acc = 0.0

    # ==================== STAGE 1: Train Head Only ====================
    stage1_epochs = min(args.stage1_epochs, args.epochs)
    logger.info("=== STARTING STAGE 1: Classifier Head Training (%d Epochs) ===", stage1_epochs)
    freeze_backbone(model)

    head_optimizer = AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=args.lr, weight_decay=1e-4)

    for epoch in range(1, stage1_epochs + 1):
        train_one_epoch(model, train_loader, criterion, head_optimizer, device, epoch, stage_name="Stage 1 Head")
        val_loss, val_acc = validate(model, val_loader, criterion, device)

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            save_checkpoint(model, head_optimizer, epoch, val_acc, class_names, best_checkpoint_path)

    # ==================== STAGE 2: Full Network Fine-Tuning ====================
    stage2_epochs = args.epochs - stage1_epochs
    if stage2_epochs > 0:
        logger.info("=== STARTING STAGE 2: Full Backbone Fine-Tuning (%d Epochs) ===", stage2_epochs)
        unfreeze_backbone(model)

        fine_optimizer = AdamW(model.parameters(), lr=args.fine_tune_lr, weight_decay=1e-4)
        scheduler = CosineAnnealingLR(fine_optimizer, T_max=stage2_epochs, eta_min=1e-6)

        for epoch in range(stage1_epochs + 1, args.epochs + 1):
            train_one_epoch(model, train_loader, criterion, fine_optimizer, device, epoch, stage_name="Stage 2 Fine-Tune")
            val_loss, val_acc = validate(model, val_loader, criterion, device)
            scheduler.step()

            if val_acc > best_val_acc:
                best_val_acc = val_acc
                save_checkpoint(model, fine_optimizer, epoch, val_acc, class_names, best_checkpoint_path)

    logger.info("Training complete! Best Validation Accuracy achieved: %.2f%%", best_val_acc)
    logger.info("Model saved at: %s", best_checkpoint_path)


if __name__ == "__main__":
    main()
