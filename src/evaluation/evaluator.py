"""
Model evaluation module
"""

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, mean_squared_error,
    mean_absolute_error, r2_score
)
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

from ..utils.logger import get_logger


class ModelEvaluator:
    """Evaluate model performance"""
    
    def __init__(self, model: nn.Module, device: Optional[str] = None):
        """
        Initialize evaluator
        
        Args:
            model: Trained model
            device: Device to run evaluation on
        """
        self.logger = get_logger(self.__class__.__name__)
        self.model = model
        
        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.device = torch.device(device)
        self.model.to(self.device)
        self.model.eval()
    
    def evaluate(
        self,
        test_loader: DataLoader,
        task_type: str = "classification"
    ) -> Dict:
        """
        Evaluate model on test data
        
        Args:
            test_loader: Test data loader
            task_type: Type of task (classification or regression)
        
        Returns:
            Dictionary of evaluation metrics
        """
        self.logger.info(f"Evaluating model on {task_type} task")
        
        # Get predictions
        predictions, targets = self._get_predictions(test_loader)
        
        # Calculate metrics
        if task_type == "classification":
            metrics = self._calculate_classification_metrics(predictions, targets)
        elif task_type == "regression":
            metrics = self._calculate_regression_metrics(predictions, targets)
        else:
            raise ValueError(f"Unknown task type: {task_type}")
        
        self.logger.info(f"Evaluation complete. Metrics: {metrics}")
        
        return metrics
    
    def _get_predictions(
        self,
        data_loader: DataLoader
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Get model predictions
        
        Args:
            data_loader: Data loader
        
        Returns:
            Tuple of (predictions, targets)
        """
        all_predictions = []
        all_targets = []
        
        with torch.no_grad():
            for batch in data_loader:
                inputs, targets = batch
                inputs = inputs.to(self.device)
                
                outputs = self.model(inputs)
                
                # Handle different output types
                if isinstance(outputs, dict):
                    # Multi-output model
                    # For now, just take the first output
                    outputs = list(outputs.values())[0]
                
                all_predictions.append(outputs.cpu().numpy())
                all_targets.append(targets.numpy())
        
        predictions = np.concatenate(all_predictions, axis=0)
        targets = np.concatenate(all_targets, axis=0)
        
        return predictions, targets
    
    def _calculate_classification_metrics(
        self,
        predictions: np.ndarray,
        targets: np.ndarray
    ) -> Dict:
        """
        Calculate classification metrics
        
        Args:
            predictions: Model predictions (logits or probabilities)
            targets: True labels
        
        Returns:
            Dictionary of metrics
        """
        # Convert logits to class predictions
        if predictions.ndim > 1:
            pred_classes = np.argmax(predictions, axis=1)
            pred_probs = self._softmax(predictions)
        else:
            pred_classes = (predictions > 0.5).astype(int)
            pred_probs = predictions
        
        metrics = {
            "accuracy": accuracy_score(targets, pred_classes),
            "precision": precision_score(
                targets, pred_classes, average='weighted', zero_division=0
            ),
            "recall": recall_score(
                targets, pred_classes, average='weighted', zero_division=0
            ),
            "f1_score": f1_score(
                targets, pred_classes, average='weighted', zero_division=0
            )
        }
        
        # ROC-AUC (for binary or multi-class)
        try:
            if pred_probs.ndim > 1:
                metrics["roc_auc"] = roc_auc_score(
                    targets, pred_probs, multi_class='ovr', average='weighted'
                )
            else:
                metrics["roc_auc"] = roc_auc_score(targets, pred_probs)
        except Exception as e:
            self.logger.warning(f"Could not calculate ROC-AUC: {e}")
            metrics["roc_auc"] = None
        
        # Confusion matrix
        metrics["confusion_matrix"] = confusion_matrix(targets, pred_classes)
        
        return metrics
    
    def _calculate_regression_metrics(
        self,
        predictions: np.ndarray,
        targets: np.ndarray
    ) -> Dict:
        """
        Calculate regression metrics
        
        Args:
            predictions: Model predictions
            targets: True values
        
        Returns:
            Dictionary of metrics
        """
        # Flatten if needed
        predictions = predictions.flatten()
        targets = targets.flatten()
        
        metrics = {
            "rmse": np.sqrt(mean_squared_error(targets, predictions)),
            "mae": mean_absolute_error(targets, predictions),
            "r2": r2_score(targets, predictions),
            "mape": self._calculate_mape(targets, predictions)
        }
        
        return metrics
    
    def _calculate_mape(
        self,
        targets: np.ndarray,
        predictions: np.ndarray
    ) -> float:
        """
        Calculate Mean Absolute Percentage Error
        
        Args:
            targets: True values
            predictions: Predicted values
        
        Returns:
            MAPE value
        """
        # Avoid division by zero
        mask = targets != 0
        if not mask.any():
            return np.nan
        
        mape = np.mean(np.abs((targets[mask] - predictions[mask]) / targets[mask])) * 100
        return mape
    
    def _softmax(self, x: np.ndarray) -> np.ndarray:
        """Apply softmax to logits"""
        exp_x = np.exp(x - np.max(x, axis=1, keepdims=True))
        return exp_x / np.sum(exp_x, axis=1, keepdims=True)
    
    def plot_confusion_matrix(
        self,
        confusion_mat: np.ndarray,
        class_names: List[str],
        save_path: Optional[Path] = None
    ):
        """
        Plot confusion matrix
        
        Args:
            confusion_mat: Confusion matrix
            class_names: List of class names
            save_path: Optional path to save plot
        """
        plt.figure(figsize=(10, 8))
        sns.heatmap(
            confusion_mat,
            annot=True,
            fmt='d',
            cmap='Blues',
            xticklabels=class_names,
            yticklabels=class_names
        )
        plt.title('Confusion Matrix')
        plt.ylabel('True Label')
        plt.xlabel('Predicted Label')
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            self.logger.info(f"Confusion matrix saved to {save_path}")
        
        plt.close()
    
    def plot_regression_results(
        self,
        predictions: np.ndarray,
        targets: np.ndarray,
        save_path: Optional[Path] = None
    ):
        """
        Plot regression results
        
        Args:
            predictions: Model predictions
            targets: True values
            save_path: Optional path to save plot
        """
        fig, axes = plt.subplots(1, 2, figsize=(15, 5))
        
        # Scatter plot
        axes[0].scatter(targets, predictions, alpha=0.5)
        axes[0].plot([targets.min(), targets.max()], 
                     [targets.min(), targets.max()], 
                     'r--', lw=2)
        axes[0].set_xlabel('True Values')
        axes[0].set_ylabel('Predictions')
        axes[0].set_title('Predictions vs True Values')
        axes[0].grid(True, alpha=0.3)
        
        # Residual plot
        residuals = targets - predictions
        axes[1].scatter(predictions, residuals, alpha=0.5)
        axes[1].axhline(y=0, color='r', linestyle='--', lw=2)
        axes[1].set_xlabel('Predictions')
        axes[1].set_ylabel('Residuals')
        axes[1].set_title('Residual Plot')
        axes[1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            self.logger.info(f"Regression plot saved to {save_path}")
        
        plt.close()
    
    def calculate_calibration_error(
        self,
        predictions: np.ndarray,
        targets: np.ndarray,
        n_bins: int = 10
    ) -> float:
        """
        Calculate Expected Calibration Error (ECE)
        
        Args:
            predictions: Predicted probabilities
            targets: True labels
            n_bins: Number of bins
        
        Returns:
            ECE value
        """
        # Get predicted probabilities for the predicted class
        if predictions.ndim > 1:
            pred_probs = np.max(self._softmax(predictions), axis=1)
            pred_classes = np.argmax(predictions, axis=1)
        else:
            pred_probs = predictions
            pred_classes = (predictions > 0.5).astype(int)
        
        # Create bins
        bin_boundaries = np.linspace(0, 1, n_bins + 1)
        bin_lowers = bin_boundaries[:-1]
        bin_uppers = bin_boundaries[1:]
        
        ece = 0.0
        for bin_lower, bin_upper in zip(bin_lowers, bin_uppers):
            # Find predictions in this bin
            in_bin = (pred_probs > bin_lower) & (pred_probs <= bin_upper)
            prop_in_bin = np.mean(in_bin)
            
            if prop_in_bin > 0:
                # Calculate accuracy in this bin
                accuracy_in_bin = np.mean(pred_classes[in_bin] == targets[in_bin])
                # Average confidence in this bin
                avg_confidence_in_bin = np.mean(pred_probs[in_bin])
                # Add to ECE
                ece += np.abs(avg_confidence_in_bin - accuracy_in_bin) * prop_in_bin
        
        return ece
    
    def generate_evaluation_report(
        self,
        metrics: Dict,
        save_path: Optional[Path] = None
    ) -> pd.DataFrame:
        """
        Generate evaluation report
        
        Args:
            metrics: Dictionary of metrics
            save_path: Optional path to save report
        
        Returns:
            DataFrame with metrics
        """
        # Convert metrics to DataFrame
        report_data = []
        for metric_name, metric_value in metrics.items():
            if metric_name != "confusion_matrix":
                report_data.append({
                    "Metric": metric_name,
                    "Value": f"{metric_value:.4f}" if isinstance(metric_value, float) else metric_value
                })
        
        report_df = pd.DataFrame(report_data)
        
        if save_path:
            report_df.to_csv(save_path, index=False)
            self.logger.info(f"Evaluation report saved to {save_path}")
        
        return report_df
