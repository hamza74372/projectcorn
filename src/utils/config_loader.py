"""
Configuration loader utility
"""

import yaml
from pathlib import Path
from typing import Any, Dict
import os
from dotenv import load_dotenv


class ConfigLoader:
    """Load and manage configuration files"""
    
    def __init__(self, config_dir: Path = None):
        """
        Initialize configuration loader
        
        Args:
            config_dir: Path to configuration directory
        """
        if config_dir is None:
            config_dir = Path(__file__).parent.parent.parent / "config"
        
        self.config_dir = Path(config_dir)
        self._configs = {}
        
        # Load environment variables
        env_file = self.config_dir.parent / ".env"
        if env_file.exists():
            load_dotenv(env_file)
    
    def load_config(self, config_name: str) -> Dict[str, Any]:
        """
        Load a configuration file
        
        Args:
            config_name: Name of the configuration file (without .yaml extension)
        
        Returns:
            Configuration dictionary
        """
        if config_name in self._configs:
            return self._configs[config_name]
        
        config_path = self.config_dir / f"{config_name}.yaml"
        
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Replace environment variables
        config = self._replace_env_vars(config)
        
        self._configs[config_name] = config
        return config
    
    def _replace_env_vars(self, config: Any) -> Any:
        """
        Recursively replace environment variable placeholders
        
        Args:
            config: Configuration object (dict, list, or str)
        
        Returns:
            Configuration with environment variables replaced
        """
        if isinstance(config, dict):
            return {k: self._replace_env_vars(v) for k, v in config.items()}
        elif isinstance(config, list):
            return [self._replace_env_vars(item) for item in config]
        elif isinstance(config, str) and config.startswith("${") and config.endswith("}"):
            env_var = config[2:-1]
            return os.getenv(env_var, config)
        else:
            return config
    
    def get(self, config_name: str, *keys, default=None) -> Any:
        """
        Get a configuration value using dot notation
        
        Args:
            config_name: Name of the configuration file
            *keys: Keys to traverse the configuration
            default: Default value if key not found
        
        Returns:
            Configuration value
        """
        config = self.load_config(config_name)
        
        for key in keys:
            if isinstance(config, dict) and key in config:
                config = config[key]
            else:
                return default
        
        return config


# Global configuration loader instance
config_loader = ConfigLoader()
