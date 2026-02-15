"""
Model training module
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from typing import Dict, Optional, Tuple
import numpy as np
from pathlib import Path
#import mlflow
import mlflow.pytorch

from ..utils.logger import get_logger
from ..utils.config_loader import config_loader


class ModelTrainer:
    """Train deep learning models"""
    
    def __init__(
        self,
        model: nn.Module,
        config: Optional[Dict] = None,
        device: Optional[str] = None
    ):
        """
        Initialize model trainer
        
        Args:
            model: PyTorch model to train
            config: Training configuration
            device: Device to train on (cuda/cpu)
        """
        self.logger = get_logger(self.__class__.__name__)
        
        if config is None:
            full_config = config_loader.load_config("model_config")
            config = full_config.get("training", {})
        
        self.config = config
        self.model = model
        
        # Set device
        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.device = torch.device(device)
        self.model.to(self.device)
        
        self.logger.info(f"Training on device: {self.device}")
        
        # Initialize optimizer
        self.optimizer = self._create_optimizer()
        
        # Initialize scheduler
        self.scheduler = self._create_scheduler()
        
        # Initialize loss functions
        self.loss_functions = self._create_loss_functions()
        
        # Training history
        self.history = {
            "train_loss": [],
            "val_loss": [],
            "epoch": []
        }
        
        # Best model tracking
        self.best_val_loss = float('inf')
        self.best_model_state = None
        self.patience_counter = 0
    
    def _create_optimizer(self) -> optim.Optimizer:
        """Create optimizer"""
        optimizer_name = self.config.get("optimizer", "adam").lower()
        lr = self.config.get("learning_rate", 0.001)
        
        if optimizer_name == "adam":
            optimizer = optim.Adam(
                self.model.parameters(),
                lr=lr,
                weight_decay=self.config.get("regularization", {}).get("l2", 0.0001)
            )
        elif optimizer_name == "sgd":
            optimizer = optim.SGD(
                self.model.parameters(),
                lr=lr,
                momentum=0.9,
                weight_decay=self.config.get("regularization", {}).get("l2", 0.0001)
            )
        elif optimizer_name == "adamw":
            optimizer = optim.AdamW(
                self.model.parameters(),
                lr=lr,
                weight_decay=self.config.get("regularization", {}).get("l2", 0.0001)
            )
        else:
            raise ValueError(f"Unknown optimizer: {optimizer_name}")
        
        return optimizer
    
    def _create_scheduler(self):
        """Create learning rate scheduler"""
        scheduler_config = self.config.get("scheduler", {})
        scheduler_type = scheduler_config.get("type", "reduce_on_plateau")
        
        if scheduler_type == "reduce_on_plateau":
            scheduler = optim.lr_scheduler.ReduceLROnPlateau(
                self.optimizer,
                mode='min',
                factor=scheduler_config.get("factor", 0.5),
                patience=scheduler_config.get("patience", 10),
                min_lr=scheduler_config.get("min_lr", 1e-6)
            )
        elif scheduler_type == "step":
            scheduler = optim.lr_scheduler.StepLR(
                self.optimizer,
                step_size=scheduler_config.get("step_size", 30),
                gamma=scheduler_config.get("gamma", 0.1)
            )
        elif scheduler_type == "cosine":
            scheduler = optim.lr_scheduler.CosineAnnealingLR(
                self.optimizer,
                T_max=self.config.get("epochs", 100),
                eta_min=scheduler_config.get("min_lr", 1e-6)
            )
        else:
            scheduler = None
        
        return scheduler
    
    def _create_loss_functions(self) -> Dict:
        """Create loss functions"""
        loss_config = self.config.get("loss_functions", {})
        
        losses = {}
        
        # Hazard classification loss
        hazard_loss_name = loss_config.get("hazard", "cross_entropy")
        if hazard_loss_name == "cross_entropy":
            losses["hazard"] = nn.CrossEntropyLoss()
        
        # Yield regression loss
        yield_loss_name = loss_config.get("yield", "mse")
        if yield_loss_name == "mse":
            losses["yield"] = nn.MSELoss()
        elif yield_loss_name == "mae":
            losses["yield"] = nn.L1Loss()
        elif yield_loss_name == "huber":
            losses["yield"] = nn.HuberLoss()
        
        return losses
    
    def train(
        self,
        train_loader: DataLoader,
        val_loader: DataLoader,
        epochs: Optional[int] = None,
        save_dir: Optional[Path] = None
    ) -> Dict:
        """
        Train the model
        
        Args:
            train_loader: Training data loader
            val_loader: Validation data loader
            epochs: Number of epochs
            save_dir: Directory to save checkpoints
        
        Returns:
            Training history
        """
        if epochs is None:
            epochs = self.config.get("epochs", 100)
        
        if save_dir is None:
            save_dir = Path("checkpoints")
        save_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"Starting training for {epochs} epochs")
        
        # Early stopping config
        early_stopping_patience = self.config.get("early_stopping", {}).get(
            "patience", 15
        )
        
        # Start MLflow run
        with mlflow.start_run():
            # Log parameters
            mlflow.log_params(self.config)
            
            for epoch in range(epochs):
                # Training phase
                train_loss = self._train_epoch(train_loader)
                
                # Validation phase
                val_loss = self._validate_epoch(val_loader)
                
                # Update learning rate
                if self.scheduler is not None:
                    if isinstance(self.scheduler, optim.lr_scheduler.ReduceLROnPlateau):
                        self.scheduler.step(val_loss)
                    else:
                        self.scheduler.step()
                
                # Log metrics
                self.history["train_loss"].append(train_loss)
                self.history["val_loss"].append(val_loss)
                self.history["epoch"].append(epoch + 1)
                
                mlflow.log_metrics({
                    "train_loss": train_loss,
                    "val_loss": val_loss,
                    "learning_rate": self.optimizer.param_groups[0]['lr']
                }, step=epoch)
                
                self.logger.info(
                    f"Epoch {epoch+1}/{epochs} - "
                    f"Train Loss: {train_loss:.4f}, Val Loss: {val_loss:.4f}"
                )
                
                # Save best model
                if val_loss < self.best_val_loss:
                    self.best_val_loss = val_loss
                    self.best_model_state = self.model.state_dict().copy()
                    self.patience_counter = 0
                    
                    # Save checkpoint
                    checkpoint_path = save_dir / "best_model.pth"
                    self._save_checkpoint(checkpoint_path, epoch, val_loss)
                    
                    self.logger.info(f"New best model saved with val_loss: {val_loss:.4f}")
                else:
                    self.patience_counter += 1
                
                # Early stopping
                if self.patience_counter >= early_stopping_patience:
                    self.logger.info(
                        f"Early stopping triggered after {epoch+1} epochs"
                    )
                    break
            
            # Load best model
            if self.best_model_state is not None:
                self.model.load_state_dict(self.best_model_state)
            
            # Log model
            mlflow.pytorch.log_model(self.model, "model")
        
        self.logger.info("Training complete")
        
        return self.history
    
    def _train_epoch(self, train_loader: DataLoader) -> float:
        """Train for one epoch"""
        self.model.train()
        total_loss = 0.0
        num_batches = 0
        
        for batch in train_loader:
            # Move batch to device
            inputs, targets = batch
            inputs = inputs.to(self.device)
            
            # Zero gradients
            self.optimizer.zero_grad()
            
            # Forward pass
            outputs = self.model(inputs)
            
            # Calculate loss
            loss = self._calculate_loss(outputs, targets)
            
            # Backward pass
            loss.backward()
            
            # Gradient clipping
            max_norm = self.config.get("gradient_clipping", {}).get("max_norm", 1.0)
            torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm)
            
            # Update weights
            self.optimizer.step()
            
            total_loss += loss.item()
            num_batches += 1
        
        return total_loss / num_batches
    
    def _validate_epoch(self, val_loader: DataLoader) -> float:
        """Validate for one epoch"""
        self.model.eval()
        total_loss = 0.0
        num_batches = 0
        
        with torch.no_grad():
            for batch in val_loader:
                inputs, targets = batch
                inputs = inputs.to(self.device)
                
                outputs = self.model(inputs)
                loss = self._calculate_loss(outputs, targets)
                
                total_loss += loss.item()
                num_batches += 1
        
        return total_loss / num_batches
    
    def _calculate_loss(self, outputs, targets) -> torch.Tensor:
        """
        Calculate loss based on model output type
        
        Args:
            outputs: Model outputs
            targets: Target values
        
        Returns:
            Loss tensor
        """
        # This is a simplified version
        # In production, handle different output types (hazard + yield)
        
        if isinstance(outputs, dict):
            # Multi-output model (hazard predictions)
            total_loss = 0.0
            for hazard_type, logits in outputs.items():
                if hazard_type in targets:
                    target = targets[hazard_type].to(self.device)
                    loss = self.loss_functions["hazard"](logits, target)
                    total_loss += loss
            return total_loss
        else:
            # Single output (yield prediction)
            targets = targets.to(self.device)
            return self.loss_functions["yield"](outputs, targets)
    
    def _save_checkpoint(self, path: Path, epoch: int, val_loss: float):
        """Save model checkpoint"""
        checkpoint = {
            "epoch": epoch,
            "model_state_dict": self.model.state_dict(),
            "optimizer_state_dict": self.optimizer.state_dict(),
            "val_loss": val_loss,
            "config": self.config
        }
        
        if self.scheduler is not None:
            checkpoint["scheduler_state_dict"] = self.scheduler.state_dict()
        
        torch.save(checkpoint, path)
    
    def load_checkpoint(self, path: Path):
        """Load model checkpoint"""
        checkpoint = torch.load(path, map_location=self.device)
        
        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.optimizer.load_state_dict(checkpoint["optimizer_state_dict"])
        
        if "scheduler_state_dict" in checkpoint and self.scheduler is not None:
            self.scheduler.load_state_dict(checkpoint["scheduler_state_dict"])
        
        self.logger.info(f"Checkpoint loaded from {path}")
        
        return checkpoint["epoch"], checkpoint["val_loss"]
