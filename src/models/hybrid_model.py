"""
Hybrid model combining hazard prediction and yield forecasting
"""

import torch
import torch.nn as nn
from typing import Dict, Tuple, Optional

from .lstm_model import LSTMHazardPredictor, LSTMYieldPredictor
from .transformer_model import TransformerHazardPredictor, TransformerYieldPredictor


class HybridPredictionModel(nn.Module):
    """
    Hybrid model that combines hazard prediction and yield forecasting
    Uses hazard predictions as additional features for yield prediction
    """
    
    def __init__(
        self,
        input_dim: int,
        hazard_config: Dict,
        yield_config: Dict,
        architecture: str = "lstm"
    ):
        """
        Initialize hybrid prediction model
        
        Args:
            input_dim: Input feature dimension
            hazard_config: Configuration for hazard predictor
            yield_config: Configuration for yield predictor
            architecture: Model architecture ("lstm" or "transformer")
        """
        super(HybridPredictionModel, self).__init__()
        
        self.architecture = architecture
        
        # Hazard predictor
        if architecture == "lstm":
            self.hazard_predictor = LSTMHazardPredictor(
                input_dim=input_dim,
                **hazard_config
            )
        elif architecture == "transformer":
            self.hazard_predictor = TransformerHazardPredictor(
                input_dim=input_dim,
                **hazard_config
            )
        else:
            raise ValueError(f"Unknown architecture: {architecture}")
        
        # Calculate hazard feature dimension
        hazard_classes = hazard_config.get("hazard_classes", {
            "drought": 4,
            "heatwave": 4,
            "flood": 4
        })
        hazard_feature_dim = sum(hazard_classes.values())
        
        # Yield predictor with additional hazard features
        yield_input_dim = input_dim + hazard_feature_dim
        
        if architecture == "lstm":
            self.yield_predictor = LSTMYieldPredictor(
                input_dim=yield_input_dim,
                **yield_config
            )
        elif architecture == "transformer":
            self.yield_predictor = TransformerYieldPredictor(
                input_dim=yield_input_dim,
                **yield_config
            )
    
    def forward(
        self,
        x: torch.Tensor,
        return_hazards: bool = True
    ) -> Tuple[torch.Tensor, Optional[Dict[str, torch.Tensor]]]:
        """
        Forward pass
        
        Args:
            x: Input tensor of shape (batch_size, seq_len, input_dim)
            return_hazards: Whether to return hazard predictions
        
        Returns:
            Tuple of (yield_prediction, hazard_predictions)
        """
        # Predict hazards
        hazard_logits = self.hazard_predictor(x)
        
        # Convert hazard logits to probabilities
        hazard_probas = {
            hazard: torch.softmax(logit, dim=-1)
            for hazard, logit in hazard_logits.items()
        }
        
        # Concatenate hazard probabilities as features
        hazard_features = torch.cat(
            [proba for proba in hazard_probas.values()],
            dim=-1
        )
        
        # Expand hazard features to match sequence length
        batch_size, seq_len, _ = x.shape
        hazard_features_expanded = hazard_features.unsqueeze(1).expand(
            batch_size, seq_len, -1
        )
        
        # Concatenate with original features
        combined_features = torch.cat([x, hazard_features_expanded], dim=-1)
        
        # Predict yield
        yield_pred = self.yield_predictor(combined_features)
        
        if return_hazards:
            return yield_pred, hazard_logits
        else:
            return yield_pred, None
    
    def predict(
        self,
        x: torch.Tensor,
        return_probabilities: bool = True
    ) -> Dict[str, torch.Tensor]:
        """
        Make predictions with interpretable outputs
        
        Args:
            x: Input tensor
            return_probabilities: Whether to return probabilities for hazards
        
        Returns:
            Dictionary containing predictions
        """
        self.eval()
        with torch.no_grad():
            yield_pred, hazard_logits = self.forward(x, return_hazards=True)
            
            results = {
                "yield_loss": yield_pred
            }
            
            if return_probabilities:
                hazard_probas = {
                    f"{hazard}_proba": torch.softmax(logit, dim=-1)
                    for hazard, logit in hazard_logits.items()
                }
                results.update(hazard_probas)
            else:
                hazard_classes = {
                    f"{hazard}_class": torch.argmax(logit, dim=-1)
                    for hazard, logit in hazard_logits.items()
                }
                results.update(hazard_classes)
        
        return results


class EnsembleModel(nn.Module):
    """
    Ensemble of multiple models for improved predictions and uncertainty
    """
    
    def __init__(
        self,
        models: list,
        weights: Optional[list] = None
    ):
        """
        Initialize ensemble model
        
        Args:
            models: List of model instances
            weights: Optional weights for each model
        """
        super(EnsembleModel, self).__init__()
        
        self.models = nn.ModuleList(models)
        
        if weights is None:
            weights = [1.0 / len(models)] * len(models)
        
        self.weights = torch.tensor(weights)
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Forward pass through ensemble
        
        Args:
            x: Input tensor
        
        Returns:
            Tuple of (mean_prediction, std_prediction)
        """
        predictions = []
        
        for model in self.models:
            if isinstance(model, HybridPredictionModel):
                pred, _ = model(x, return_hazards=False)
            else:
                pred = model(x)
            predictions.append(pred)
        
        # Stack predictions
        predictions = torch.stack(predictions)
        
        # Weighted average
        weighted_pred = (predictions * self.weights.view(-1, 1, 1)).sum(dim=0)
        
        # Standard deviation across models
        std_pred = predictions.std(dim=0)
        
        return weighted_pred, std_pred
    
    def predict_with_uncertainty(
        self,
        x: torch.Tensor
    ) -> Dict[str, torch.Tensor]:
        """
        Predict with uncertainty estimates
        
        Args:
            x: Input tensor
        
        Returns:
            Dictionary with mean, std, and confidence intervals
        """
        self.eval()
        with torch.no_grad():
            mean_pred, std_pred = self.forward(x)
            
            # 95% confidence interval (assuming normal distribution)
            lower_bound = mean_pred - 1.96 * std_pred
            upper_bound = mean_pred + 1.96 * std_pred
            
            return {
                "mean": mean_pred,
                "std": std_pred,
                "lower_95": lower_bound,
                "upper_95": upper_bound
            }


class MultiTaskModel(nn.Module):
    """
    Multi-task learning model with shared encoder
    """
    
    def __init__(
        self,
        input_dim: int,
        shared_config: Dict,
        hazard_config: Dict,
        yield_config: Dict,
        architecture: str = "lstm"
    ):
        """
        Initialize multi-task model
        
        Args:
            input_dim: Input feature dimension
            shared_config: Configuration for shared encoder
            hazard_config: Configuration for hazard task
            yield_config: Configuration for yield task
            architecture: Model architecture
        """
        super(MultiTaskModel, self).__init__()
        
        # Shared encoder
        if architecture == "lstm":
            self.shared_encoder = nn.LSTM(
                input_size=input_dim,
                hidden_size=shared_config["hidden_dim"],
                num_layers=shared_config["num_layers"],
                dropout=shared_config.get("dropout", 0.3),
                bidirectional=shared_config.get("bidirectional", True),
                batch_first=True
            )
            encoder_output_dim = shared_config["hidden_dim"] * (
                2 if shared_config.get("bidirectional", True) else 1
            )
        else:
            raise NotImplementedError(f"Architecture {architecture} not implemented")
        
        # Task-specific heads
        hazard_classes = hazard_config.get("hazard_classes", {
            "drought": 4,
            "heatwave": 4,
            "flood": 4
        })
        
        self.hazard_heads = nn.ModuleDict({
            hazard: nn.Sequential(
                nn.Linear(encoder_output_dim, hazard_config["hidden_dim"]),
                nn.ReLU(),
                nn.Dropout(hazard_config.get("dropout", 0.3)),
                nn.Linear(hazard_config["hidden_dim"], num_classes)
            )
            for hazard, num_classes in hazard_classes.items()
        })
        
        self.yield_head = nn.Sequential(
            nn.Linear(encoder_output_dim, yield_config["hidden_dim"]),
            nn.ReLU(),
            nn.Dropout(yield_config.get("dropout", 0.3)),
            nn.Linear(yield_config["hidden_dim"], 1)
        )
    
    def forward(self, x: torch.Tensor) -> Tuple[Dict[str, torch.Tensor], torch.Tensor]:
        """
        Forward pass
        
        Args:
            x: Input tensor
        
        Returns:
            Tuple of (hazard_predictions, yield_prediction)
        """
        # Shared encoding
        encoded, _ = self.shared_encoder(x)
        last_output = encoded[:, -1, :]
        
        # Hazard predictions
        hazard_preds = {
            hazard: head(last_output)
            for hazard, head in self.hazard_heads.items()
        }
        
        # Yield prediction
        yield_pred = self.yield_head(last_output)
        
        return hazard_preds, yield_pred
