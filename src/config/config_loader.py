# Configuration Loader Module

import yaml
import os
from pathlib import Path
from typing import Dict, Any
import logging


class ConfigLoader:
    """
    Load and manage application configuration
    """

    DEFAULT_CONFIG_PATH = Path(__file__).parent.parent.parent / 'config' / 'default.yaml'

    def __init__(self, config_path: str = None):
        self.config_path = config_path
        self.logger = logging.getLogger(__name__)

    def load(self) -> Dict[str, Any]:
        """
        Load configuration from YAML file
        """

        # Start with default config
        config = self._load_default_config()

        # Override with custom config if provided
        if self.config_path:
            custom_config = self._load_config_file(self.config_path)
            config = self._merge_configs(config, custom_config)

        # Override with environment variables
        config = self._apply_env_overrides(config)

        self._validate_config(config)
        return config

    def _load_default_config(self) -> Dict[str, Any]:
        """Load default configuration"""
        return self._load_config_file(self.DEFAULT_CONFIG_PATH)

    def _load_config_file(self, file_path: str) -> Dict[str, Any]:
        """
        Load configuration from YAML file
        """
        try:
            path = Path(file_path)
            if not path.exists():
                raise FileNotFoundError(f"Config file not found: {file_path}")

            with open(path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            self.logger.info(f"Đã load config từ: {file_path}")
            return config or {}

        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in config file {file_path}: {e}")
        except Exception as e:
            raise RuntimeError(f"Error loading config file {file_path}: {e}")

    def _merge_configs(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """
        Merge two configuration dictionaries
        """
        result = base.copy()

        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_configs(result[key], value)
            else:
                result[key] = value

        return result

    def _apply_env_overrides(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply environment variable overrides
        """

        # Define environment variable mappings
        env_mappings = {
            'SGX_BASE_URL': ['sgx', 'base_url'],
            'SGX_DOWNLOAD_PATH': ['files', 'download_path'],
            'SGX_MAX_RETRIES': ['sgx', 'max_retries'],
            'SGX_TIMEOUT': ['sgx', 'timeout'],
            'SGX_DAILY_TIME': ['schedule', 'daily_time'],
            'SGX_LOG_LEVEL': ['logging', 'level'],
        }

        for env_var, config_path in env_mappings.items():
            env_value = os.getenv(env_var)
            if env_value:
                self._set_nested_config(config, config_path, env_value)
                self.logger.debug(f"Applied env override: {env_var}")

        return config

    def _set_nested_config(self, config: Dict[str, Any], path: list, value: str):
        """
        Set nested configuration value
        """
        current = config
        for key in path[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]

        # Try to convert value to appropriate type
        final_key = path[-1]
        if final_key in current:
            original_type = type(current[final_key])
            if original_type == int:
                value = int(value)
            elif original_type == bool:
                value = value.lower() in ('true', '1', 'yes', 'on')
            elif original_type == float:
                value = float(value)

        current[final_key] = value

    def _validate_config(self, config: Dict[str, Any]):
        """
        Validate configuration
        """
        required_sections = ['sgx', 'files', 'schedule']
        for section in required_sections:
            if section not in config:
                raise ValueError(f"Missing required config section: {section}")

        # Validate SGX section
        sgx_config = config['sgx']
        if 'base_url' not in sgx_config:
            raise ValueError("Missing sgx.base_url in configuration")

        # Validate files section
        files_config = config['files']
        if 'download_path' not in files_config:
            raise ValueError("Missing files.download_path in configuration")

        # Create download directory if it doesn't exist
        download_path = Path(files_config['download_path'])
        download_path.mkdir(parents=True, exist_ok=True)

        self.logger.info("Configuration validation passed")
