"""
Transformer-based models for spatiotemporal prediction
"""

import torch
import torch.nn as nn
import math
from typing import Optional, Dict


class PositionalEncoding(nn.Module):
    """Positional encoding for transformer"""
    
    def __init__(self, d_model: int, max_len: int = 5000, dropout: float = 0.1):
        super(PositionalEncoding, self).__init__()
        self.dropout = nn.Dropout(p=dropout)
        
        # Create positional encoding matrix
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(
            torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model)
        )
        
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0)
        
        self.register_buffer('pe', pe)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: Tensor of shape (batch_size, seq_len, d_model)
        """
        x = x + self.pe[:, :x.size(1), :]
        return self.dropout(x)


class TransformerHazardPredictor(nn.Module):
    """
    Transformer model for multi-hazard prediction
    Uses self-attention to capture temporal dependencies
    """
    
    def __init__(
        self,
        input_dim: int,
        d_model: int = 256,
        nhead: int = 8,
        num_encoder_layers: int = 6,
        dim_feedforward: int = 1024,
        dropout: float = 0.1,
        hazard_classes: Optional[Dict[str, int]] = None
    ):
        """
        Initialize Transformer hazard predictor
        
        Args:
            input_dim: Input feature dimension
            d_model: Dimension of model embeddings
            nhead: Number of attention heads
            num_encoder_layers: Number of transformer encoder layers
            dim_feedforward: Dimension of feedforward network
            dropout: Dropout rate
            hazard_classes: Dictionary mapping hazard types to number of classes
        """
        super(TransformerHazardPredictor, self).__init__()
        
        if hazard_classes is None:
            hazard_classes = {
                "drought": 4,
                "heatwave": 4,
                "flood": 4
            }
        
        self.d_model = d_model
        self.hazard_classes = hazard_classes
        
        # Input projection
        self.input_projection = nn.Linear(input_dim, d_model)
        
        # Positional encoding
        self.pos_encoder = PositionalEncoding(d_model, dropout=dropout)
        
        # Transformer encoder
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            activation='gelu',
            batch_first=True
        )
        
        self.transformer_encoder = nn.TransformerEncoder(
            encoder_layer,
            num_layers=num_encoder_layers
        )
        
        # Output heads for each hazard type
        self.hazard_heads = nn.ModuleDict({
            hazard: nn.Sequential(
                nn.Linear(d_model, d_model // 2),
                nn.GELU(),
                nn.Dropout(dropout),
                nn.Linear(d_model // 2, num_classes)
            )
            for hazard, num_classes in hazard_classes.items()
        })
    
    def forward(
        self,
        x: torch.Tensor,
        mask: Optional[torch.Tensor] = None
    ) -> Dict[str, torch.Tensor]:
        """
        Forward pass
        
        Args:
            x: Input tensor of shape (batch_size, seq_len, input_dim)
            mask: Optional attention mask
        
        Returns:
            Dictionary mapping hazard types to logits
        """
        # Project input to d_model dimension
        x = self.input_projection(x) * math.sqrt(self.d_model)
        
        # Add positional encoding
        x = self.pos_encoder(x)
        
        # Transformer encoding
        encoded = self.transformer_encoder(x, mask=mask)
        
        # Use the last time step for prediction
        last_output = encoded[:, -1, :]
        
        # Hazard-specific predictions
        outputs = {}
        for hazard, head in self.hazard_heads.items():
            outputs[hazard] = head(last_output)
        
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


class TransformerYieldPredictor(nn.Module):
    """
    Transformer model for yield prediction
    """
    
    def __init__(
        self,
        input_dim: int,
        d_model: int = 256,
        nhead: int = 8,
        num_encoder_layers: int = 6,
        dim_feedforward: int = 1024,
        dropout: float = 0.1,
        output_dim: int = 1
    ):
        """
        Initialize Transformer yield predictor
        
        Args:
            input_dim: Input feature dimension
            d_model: Dimension of model embeddings
            nhead: Number of attention heads
            num_encoder_layers: Number of transformer encoder layers
            dim_feedforward: Dimension of feedforward network
            dropout: Dropout rate
            output_dim: Output dimension
        """
        super(TransformerYieldPredictor, self).__init__()
        
        self.d_model = d_model
        
        # Input projection
        self.input_projection = nn.Linear(input_dim, d_model)
        
        # Positional encoding
        self.pos_encoder = PositionalEncoding(d_model, dropout=dropout)
        
        # Transformer encoder
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            activation='gelu',
            batch_first=True
        )
        
        self.transformer_encoder = nn.TransformerEncoder(
            encoder_layer,
            num_layers=num_encoder_layers
        )
        
        # Output head
        self.output_head = nn.Sequential(
            nn.Linear(d_model, d_model // 2),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_model // 2, d_model // 4),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_model // 4, output_dim)
        )
    
    def forward(
        self,
        x: torch.Tensor,
        mask: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """
        Forward pass
        
        Args:
            x: Input tensor of shape (batch_size, seq_len, input_dim)
            mask: Optional attention mask
        
        Returns:
            Predicted yield loss tensor
        """
        # Project input to d_model dimension
        x = self.input_projection(x) * math.sqrt(self.d_model)
        
        # Add positional encoding
        x = self.pos_encoder(x)
        
        # Transformer encoding
        encoded = self.transformer_encoder(x, mask=mask)
        
        # Use the last time step for prediction
        last_output = encoded[:, -1, :]
        
        # Output prediction
        output = self.output_head(last_output)
        
        return output


class SpatioTemporalTransformer(nn.Module):
    """
    Advanced transformer with spatial and temporal attention
    For multi-location, multi-time prediction
    """
    
    def __init__(
        self,
        input_dim: int,
        d_model: int = 256,
        nhead: int = 8,
        num_layers: int = 6,
        dim_feedforward: int = 1024,
        dropout: float = 0.1,
        num_locations: int = 10
    ):
        """
        Initialize Spatiotemporal Transformer
        
        Args:
            input_dim: Input feature dimension
            d_model: Dimension of model embeddings
            nhead: Number of attention heads
            num_layers: Number of transformer layers
            dim_feedforward: Dimension of feedforward network
            dropout: Dropout rate
            num_locations: Number of spatial locations
        """
        super(SpatioTemporalTransformer, self).__init__()
        
        self.d_model = d_model
        self.num_locations = num_locations
        
        # Input projection
        self.input_projection = nn.Linear(input_dim, d_model)
        
        # Temporal positional encoding
        self.temporal_pos_encoder = PositionalEncoding(d_model, dropout=dropout)
        
        # Spatial embedding
        self.spatial_embedding = nn.Embedding(num_locations, d_model)
        
        # Transformer encoder
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            activation='gelu',
            batch_first=True
        )
        
        self.transformer_encoder = nn.TransformerEncoder(
            encoder_layer,
            num_layers=num_layers
        )
        
        # Output projection
        self.output_projection = nn.Linear(d_model, input_dim)
    
    def forward(
        self,
        x: torch.Tensor,
        location_ids: torch.Tensor,
        mask: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """
        Forward pass
        
        Args:
            x: Input tensor of shape (batch_size, seq_len, input_dim)
            location_ids: Location IDs of shape (batch_size, seq_len)
            mask: Optional attention mask
        
        Returns:
            Output tensor
        """
        # Project input
        x = self.input_projection(x)
        
        # Add temporal positional encoding
        x = self.temporal_pos_encoder(x)
        
        # Add spatial embedding
        spatial_emb = self.spatial_embedding(location_ids)
        x = x + spatial_emb
        
        # Transformer encoding
        encoded = self.transformer_encoder(x, mask=mask)
        
        # Output projection
        output = self.output_projection(encoded)
        
        return output
