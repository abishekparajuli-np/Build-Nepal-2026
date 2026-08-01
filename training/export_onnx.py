"""
FarmWatch - ONNX Model Export and Verification Tool
===================================================

This module loads a trained PyTorch MobileNetV3-Small disease classification model
checkpoint and exports it to the ONNX (Open Neural Network Exchange) format with opset 12.

Key Features:
- Supports dynamic batch size execution via ONNX dynamic_axes.
- Validates model architecture graph structure with the `onnx` library.
- Verifies numerical consistency between PyTorch and ONNX Runtime inference outputs.
- CLI options for specifying checkpoint file, target export path, opset version, and class count.
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Tuple, List, Optional, Any

import numpy as np
import torch
import torch.nn as nn
from torchvision.models import mobilenet_v3_small

try:
    import onnx
    import onnxruntime as ort
except ImportError:
    onnx = None
    ort = None

# Setup structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger: logging.Logger = logging.getLogger("FarmWatch.ExportONNX")


def build_mobilenet_v3(num_classes: int = 38) -> nn.Module:
    """
    Construct MobileNetV3-Small model architecture with customized output linear layer.

    Args:
        num_classes (int): Number of output classification targets.

    Returns:
        nn.Module: MobileNetV3 model instance.
    """
    model = mobilenet_v3_small(weights=None)
    in_features: int = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_features=in_features, out_features=num_classes)
    return model


def load_checkpoint(checkpoint_path: str, default_num_classes: int = 38) -> Tuple[nn.Module, Optional[List[str]]]:
    """
    Load PyTorch checkpoint file and instantiate configured model.

    Args:
        checkpoint_path (str): Path to saved PyTorch .pth / .pt checkpoint file.
        default_num_classes (int): Fallback number of classes if not present in state dict metadata.

    Returns:
        Tuple[nn.Module, Optional[List[str]]]: (model_in_eval_mode, class_names_or_None)
    """
    path = Path(checkpoint_path)
    if not path.exists():
        raise FileNotFoundError(f"Checkpoint file not found: '{checkpoint_path}'")

    logger.info("Loading PyTorch checkpoint from '%s'...", checkpoint_path)
    checkpoint = torch.load(checkpoint_path, map_location="cpu")

    class_names: Optional[List[str]] = None
    num_classes = default_num_classes

    if isinstance(checkpoint, dict):
        if "num_classes" in checkpoint:
            num_classes = checkpoint["num_classes"]
        if "class_names" in checkpoint:
            class_names = checkpoint["class_names"]
        
        state_dict = checkpoint.get("state_dict", checkpoint)
    else:
        state_dict = checkpoint

    model = build_mobilenet_v3(num_classes=num_classes)
    
    # Try loading state dict directly or with strict=False if prefixes differ
    try:
        model.load_state_dict(state_dict, strict=True)
    except RuntimeError as err:
        logger.warning("Strict load_state_dict failed (%s). Retrying with strict=False...", err)
        model.load_state_dict(state_dict, strict=False)

    model.eval()
    logger.info("Successfully loaded checkpoint (num_classes=%d).", num_classes)
    return model, class_names


def export_to_onnx(
    model: nn.Module,
    output_path: str,
    opset_version: int = 12,
    input_shape: Tuple[int, int, int, int] = (1, 3, 224, 224)
) -> None:
    """
    Export PyTorch model to ONNX format with dynamic batching.

    Args:
        model (nn.Module): PyTorch model in eval mode.
        output_path (str): File path for exported ONNX model.
        opset_version (int): ONNX opset version (default: 12).
        input_shape (Tuple[int, int, int, int]): Dummy input tensor shape (B, C, H, W).
    """
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    dummy_input = torch.randn(*input_shape, dtype=torch.float32)

    logger.info("Exporting model to ONNX format (opset=%d) at '%s'...", opset_version, output_path)
    
    torch.onnx.export(
        model,
        dummy_input,
        str(output_file),
        export_params=True,
        opset_version=opset_version,
        do_constant_folding=True,
        input_names=['input'],
        output_names=['output'],
        dynamic_axes={
            'input': {0: 'batch_size'},
            'output': {0: 'batch_size'}
        }
    )

    logger.info("Export finished. Validating ONNX file structure...")

    if onnx is not None:
        try:
            onnx_model = onnx.load(str(output_file))
            onnx.checker.check_model(onnx_model)
            logger.info("ONNX graph validation passed successfully.")
        except Exception as err:
            logger.error("ONNX model check failed: %s", err)
            raise
    else:
        logger.warning("Package 'onnx' is not installed; skipping structural graph validation.")


def verify_onnx_runtime(
    torch_model: nn.Module,
    onnx_path: str,
    tolerance: float = 1e-4
) -> bool:
    """
    Verify numeric inference consistency between PyTorch and ONNX Runtime.

    Args:
        torch_model (nn.Module): Evaluated PyTorch model.
        onnx_path (str): Path to exported ONNX model file.
        tolerance (float): Maximum acceptable absolute difference.

    Returns:
        bool: True if validation succeeds within tolerance threshold.
    """
    if ort is None:
        logger.warning("Package 'onnxruntime' is not installed; skipping runtime output comparison.")
        return True

    logger.info("Verifying ONNX model execution with ONNX Runtime...")
    
    np.random.seed(42)
    dummy_np = np.random.randn(1, 3, 224, 224).astype(np.float32)
    dummy_tensor = torch.from_numpy(dummy_np)

    # 1. PyTorch inference
    torch_model.eval()
    with torch.no_grad():
        torch_output = torch_model(dummy_tensor).numpy()

    # 2. ONNX Runtime inference
    ort_session = ort.InferenceSession(onnx_path, providers=['CPUExecutionProvider'])
    ort_inputs = {ort_session.get_inputs()[0].name: dummy_np}
    ort_output = ort_session.run(None, ort_inputs)[0]

    # 3. Calculate max absolute difference
    max_diff = float(np.max(np.abs(torch_output - ort_output)))
    mean_diff = float(np.mean(np.abs(torch_output - ort_output)))

    logger.info("Verification metrics -> Max Abs Error: %.6e, Mean Abs Error: %.6e", max_diff, mean_diff)

    if max_diff <= tolerance:
        logger.info("SUCCESS: ONNX Runtime output matches PyTorch model within tolerance threshold (%.1e).", tolerance)
        return True
    else:
        logger.warning("WARNING: Output difference (%.6e) exceeds tolerance threshold (%.1e).", max_diff, tolerance)
        return False


def main() -> None:
    """Parse CLI options and execute ONNX export and verification workflow."""
    parser = argparse.ArgumentParser(description="FarmWatch PyTorch to ONNX Model Exporter")
    parser.add_argument("--checkpoint", type=str, required=True, help="Path to PyTorch .pth model checkpoint")
    parser.add_argument("--output", type=str, required=True, help="Target file path for output .onnx model")
    parser.add_argument("--opset", type=int, default=12, help="ONNX opset version (default: 12)")
    parser.add_argument("--num_classes", type=int, default=38, help="Number of disease classes (default: 38)")
    
    args = parser.parse_args()

    try:
        model, class_names = load_checkpoint(args.checkpoint, default_num_classes=args.num_classes)
        export_to_onnx(model, args.output, opset_version=args.opset)
        verify_onnx_runtime(model, args.output)
        logger.info("ONNX export pipeline completed successfully.")
    except Exception as err:
        logger.error("ONNX export pipeline failed: %s", err, exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
