"""
LSTM-based models for hazard prediction and yield forecasting
"""

import torch
import torch.nn as nn
from typing import Dict, Tuple, Optional


class LSTMHazardPredictor(nn.Module):
    """
    LSTM model for multi-hazard classification
    Predicts drought, heatwave, and flood severity
    """
    
    def __init__(
        self,
        input_dim: int,
        hidden_dims: list,
        num_layers: int,
        dropout: float = 0.3,
        bidirectional: bool = True,
        hazard_classes: Dict[str, int] = None
    ):
        """
        Initialize LSTM hazard predictor
        
        Args:
            input_dim: Input feature dimension
            hidden_dims: List of hidden layer dimensions
            num_layers: Number of LSTM layers
            dropout: Dropout rate
            bidirectional: Whether to use bidirectional LSTM
            hazard_classes: Dictionary mapping hazard types to number of classes
        """
        super(LSTMHazardPredictor, self).__init__()
        
        if hazard_classes is None:
            hazard_classes = {
                "drought": 4,  # none, mild, moderate, severe
                "heatwave": 4,
                "flood": 4
            }
        
        self.input_dim = input_dim
        self.hidden_dims = hidden_dims
        self.num_layers = num_layers
        self.bidirectional = bidirectional
        self.hazard_classes = hazard_classes
        
        # LSTM layers
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dims[0],
            num_layers=num_layers,
            dropout=dropout if num_layers > 1 else 0,
            bidirectional=bidirectional,
            batch_first=True
        )
        
        # Calculate LSTM output dimension
        lstm_output_dim = hidden_dims[0] * (2 if bidirectional else 1)
        
        # Fully connected layers
        fc_layers = []
        prev_dim = lstm_output_dim
        
        for hidden_dim in hidden_dims[1:]:
            fc_layers.extend([
                nn.Linear(prev_dim, hidden_dim),
                nn.ReLU(),
                nn.Dropout(dropout),
                nn.BatchNorm1d(hidden_dim)
            ])
            prev_dim = hidden_dim
        
        self.fc_layers = nn.Sequential(*fc_layers)
        
        # Output heads for each hazard type
        self.hazard_heads = nn.ModuleDict({
            hazard: nn.Linear(prev_dim, num_classes)
            for hazard, num_classes in hazard_classes.items()
        })
    
    def forward(
        self,
        x: torch.Tensor,
        hidden: Optional[Tuple[torch.Tensor, torch.Tensor]] = None
    ) -> Dict[str, torch.Tensor]:
        """
        Forward pass
        
        Args:
            x: Input tensor of shape (batch_size, seq_len, input_dim)
            hidden: Optional hidden state tuple (h_0, c_0)
        
        Returns:
            Dictionary mapping hazard types to logits
        """
        # LSTM forward pass
        lstm_out, hidden = self.lstm(x, hidden)
        
        # Use the last time step output
        last_output = lstm_out[:, -1, :]
        
        # Fully connected layers
        features = self.fc_layers(last_output)
        
        # Hazard-specific predictions
        outputs = {}
        for hazard, head in self.hazard_heads.items():
            outputs[hazard] = head(features)
        
        return outputs
    
    def predict_proba(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        """
        Predict probabilities for each hazard
        
        Args:
            x: Input tensor
        
        Returns:
            Dictionary mapping hazard types to probability distributions
        """
        self.eval()
        with torch.no_grad():
            logits = self.forward(x)
            probas = {
                hazard: torch.softmax(logit, dim=-1)
                for hazard, logit in logits.items()
            }
        return probas


class LSTMYieldPredictor(nn.Module):
    """
    LSTM model for corn yield prediction
    Predicts yield loss percentage based on weather conditions and hazards
    """
    
    def __init__(
        self,
        input_dim: int,
        hidden_dims: list,
        num_layers: int,
        dropout: float = 0.3,
        bidirectional: bool = True,
        output_dim: int = 1
    ):
        """
        Initialize LSTM yield predictor
        
        Args:
            input_dim: Input feature dimension
            hidden_dims: List of hidden layer dimensions
            num_layers: Number of LSTM layers
            dropout: Dropout rate
            bidirectional: Whether to use bidirectional LSTM
            output_dim: Output dimension (1 for yield loss percentage)
        """
        super(LSTMYieldPredictor, self).__init__()
        
        self.input_dim = input_dim
        self.hidden_dims = hidden_dims
        self.num_layers = num_layers
        self.bidirectional = bidirectional
        self.output_dim = output_dim
        
        # LSTM layers
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dims[0],
            num_layers=num_layers,
            dropout=dropout if num_layers > 1 else 0,
            bidirectional=bidirectional,
            batch_first=True
        )
        
        # Calculate LSTM output dimension
        lstm_output_dim = hidden_dims[0] * (2 if bidirectional else 1)
        
        # Fully connected layers
        fc_layers = []
        prev_dim = lstm_output_dim
        
        for hidden_dim in hidden_dims[1:]:
            fc_layers.extend([
                nn.Linear(prev_dim, hidden_dim),
                nn.ReLU(),
                nn.Dropout(dropout),
                nn.BatchNorm1d(hidden_dim)
            ])
            prev_dim = hidden_dim
        
        self.fc_layers = nn.Sequential(*fc_layers)
        
        # Output layer
        self.output_layer = nn.Linear(prev_dim, output_dim)
    
    def forward(
        self,
        x: torch.Tensor,
        hidden: Optional[Tuple[torch.Tensor, torch.Tensor]] = None
    ) -> torch.Tensor:
        """
        Forward pass
        
        Args:
            x: Input tensor of shape (batch_size, seq_len, input_dim)
            hidden: Optional hidden state tuple (h_0, c_0)
        
        Returns:
            Predicted yield loss tensor of shape (batch_size, output_dim)
        """
        # LSTM forward pass
        lstm_out, hidden = self.lstm(x, hidden)
        
        # Use the last time step output
        last_output = lstm_out[:, -1, :]
        
        # Fully connected layers
        features = self.fc_layers(last_output)
        
        # Output layer
        output = self.output_layer(features)
        
        return output


class BayesianLSTM(nn.Module):
    """
    Bayesian LSTM for uncertainty quantification
    Uses dropout at inference time for Monte Carlo sampling
    """
    
    def __init__(
        self,
        input_dim: int,
        hidden_dims: list,
        num_layers: int,
        dropout: float = 0.3,
        bidirectional: bool = True,
        output_dim: int = 1
    ):
        """
        Initialize Bayesian LSTM
        
        Args:
            input_dim: Input feature dimension
            hidden_dims: List of hidden layer dimensions
            num_layers: Number of LSTM layers
            dropout: Dropout rate (used during inference)
            bidirectional: Whether to use bidirectional LSTM
            output_dim: Output dimension
        """
        super(BayesianLSTM, self).__init__()
        
        self.dropout_rate = dropout
        
        # LSTM layers
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dims[0],
            num_layers=num_layers,
            dropout=dropout if num_layers > 1 else 0,
            bidirectional=bidirectional,
            batch_first=True
        )
        
        # Calculate LSTM output dimension
        lstm_output_dim = hidden_dims[0] * (2 if bidirectional else 1)
        
        # Fully connected layers with dropout
        fc_layers = []
        prev_dim = lstm_output_dim
        
        for hidden_dim in hidden_dims[1:]:
            fc_layers.extend([
                nn.Linear(prev_dim, hidden_dim),
                nn.ReLU(),
                nn.Dropout(dropout),  # Always active
                nn.BatchNorm1d(hidden_dim)
            ])
            prev_dim = hidden_dim
        
        self.fc_layers = nn.Sequential(*fc_layers)
        
        # Output layer
        self.output_layer = nn.Linear(prev_dim, output_dim)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass with dropout always enabled"""
        # Enable dropout during inference
        self.train()
        
        lstm_out, _ = self.lstm(x)
        last_output = lstm_out[:, -1, :]
        features = self.fc_layers(last_output)
        output = self.output_layer(features)
        
        return output
    
    def predict_with_uncertainty(
        self,
        x: torch.Tensor,
        num_samples: int = 100
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Predict with uncertainty using Monte Carlo dropout
        
        Args:
            x: Input tensor
            num_samples: Number of MC samples
        
        Returns:
            Tuple of (mean_prediction, std_prediction)
        """
        predictions = []
        
        for _ in range(num_samples):
            pred = self.forward(x)
            predictions.append(pred)
        
        predictions = torch.stack(predictions)
        
        mean_pred = predictions.mean(dim=0)
        std_pred = predictions.std(dim=0)
        
        return mean_pred, std_pred
