"""
Script to train the corn yield prediction model
"""

import argparse
import sys
from pathlib import Path
import torch
from torch.utils.data import DataLoader, TensorDataset
import numpy as np

# Add src to path
sys.path.append(str(Path(__file__).parent.parent))

from src.models.hybrid_model import HybridPredictionModel
from src.training.trainer import ModelTrainer
from src.utils.logger import setup_logger
from src.utils.config_loader import config_loader


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="Train corn yield prediction model"
    )
    
    parser.add_argument(
        "--config",
        type=str,
        default="model_config",
        help="Configuration file name"
    )
    
    parser.add_argument(
        "--data-path",
        type=str,
        required=True,
        help="Path to training data"
    )
    
    parser.add_argument(
        "--output-dir",
        type=str,
        default="models",
        help="Output directory for trained models"
    )
    
    parser.add_argument(
        "--epochs",
        type=int,
        default=None,
        help="Number of training epochs"
    )
    
    parser.add_argument(
        "--batch-size",
        type=int,
        default=None,
        help="Batch size for training"
    )
    
    parser.add_argument(
        "--device",
        type=str,
        default=None,
        help="Device to train on (cuda/cpu)"
    )
    
    return parser.parse_args()


def load_data(data_path: Path):
    """
    Load training data
    
    Args:
        data_path: Path to data file
    
    Returns:
        Tuple of (train_loader, val_loader, test_loader)
    """
    # In production, load from processed data files
    # For now, create dummy data for demonstration
    
    # Dummy data dimensions
    num_samples = 1000
    seq_len = 30
    input_dim = 50
    
    # Generate random data
    X = torch.randn(num_samples, seq_len, input_dim)
    y = torch.randn(num_samples, 1)
    
    # Split data
    train_size = int(0.7 * num_samples)
    val_size = int(0.2 * num_samples)
    
    X_train = X[:train_size]
    y_train = y[:train_size]
    
    X_val = X[train_size:train_size+val_size]
    y_val = y[train_size:train_size+val_size]
    
    X_test = X[train_size+val_size:]
    y_test = y[train_size+val_size:]
    
    # Create data loaders
    train_dataset = TensorDataset(X_train, y_train)
    val_dataset = TensorDataset(X_val, y_val)
    test_dataset = TensorDataset(X_test, y_test)
    
    train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=32, shuffle=False)
    test_loader = DataLoader(test_dataset, batch_size=32, shuffle=False)
    
    return train_loader, val_loader, test_loader


def main():
    """Main training function"""
    args = parse_args()
    
    # Setup logger
    logger = setup_logger("train", log_level="INFO")
    logger.info("Starting model training")
    
    # Load configuration
    config = config_loader.load_config(args.config)
    model_config = config.get("model", {})
    
    # Override config with command line arguments
    if args.batch_size:
        config["training"]["batch_size"] = args.batch_size
    if args.epochs:
        config["training"]["epochs"] = args.epochs
    
    # Load data
    logger.info(f"Loading data from {args.data_path}")
    train_loader, val_loader, test_loader = load_data(Path(args.data_path))
    
    # Create model
    logger.info("Creating model")
    input_dim = 50  # Should match data
    
    hazard_config = {
        "hidden_dims": model_config["hazard_classifier"]["hidden_dims"],
        "num_layers": model_config["hazard_classifier"]["num_layers"],
        "dropout": model_config["hazard_classifier"]["dropout"],
        "bidirectional": model_config["hazard_classifier"]["bidirectional"],
        "hazard_classes": model_config["hazard_classifier"]["output_classes"]
    }
    
    yield_config = {
        "hidden_dims": model_config["yield_predictor"]["hidden_dims"],
        "num_layers": model_config["yield_predictor"]["num_layers"],
        "dropout": model_config["yield_predictor"]["dropout"],
        "bidirectional": model_config["yield_predictor"]["bidirectional"],
        "output_dim": model_config["yield_predictor"]["output_dim"]
    }
    
    model = HybridPredictionModel(
        input_dim=input_dim,
        hazard_config=hazard_config,
        yield_config=yield_config,
        architecture=model_config["type"]
    )
    
    logger.info(f"Model created with {sum(p.numel() for p in model.parameters())} parameters")
    
    # Create trainer
    trainer = ModelTrainer(
        model=model,
        config=config.get("training"),
        device=args.device
    )
    
    # Train model
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    history = trainer.train(
        train_loader=train_loader,
        val_loader=val_loader,
        save_dir=output_dir
    )
    
    logger.info("Training complete")
    logger.info(f"Best validation loss: {trainer.best_val_loss:.4f}")
    
    # Save final model
    final_model_path = output_dir / "final_model.pth"
    torch.save(model.state_dict(), final_model_path)
    logger.info(f"Final model saved to {final_model_path}")


if __name__ == "__main__":
    main()
