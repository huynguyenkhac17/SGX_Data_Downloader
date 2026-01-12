# Logger Setup Module

import logging.config
import yaml
from pathlib import Path
from typing import Dict, Any


def setup_logging(config: Dict[str, Any], verbose: bool = False):
    """
    Setup logging configuration
    """
    # Load logging configuration from file if specified
    logging_config_path = config.get('logging', {}).get('config_file')
    if logging_config_path:
        config_path = Path(logging_config_path)
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                logging_config = yaml.safe_load(f)
        else:
            # If file not found, fallback to basic config
            logging_config = _get_basic_logging_config(config, verbose)
    else:
        logging_config = _get_basic_logging_config(config, verbose)

    # Ensure log directory exists before configuring
    _ensure_log_directories(logging_config)
    
    logging.config.dictConfig(logging_config)


def _ensure_log_directories(logging_config: Dict[str, Any]):
    """
    Create log directories if they don't exist
    """
    handlers = logging_config.get('handlers', {})
    for handler_name, handler_config in handlers.items():
        if handler_config.get('class') == 'logging.FileHandler':
            log_file = handler_config.get('filename')
            if log_file:
                log_path = Path(log_file)
                log_path.parent.mkdir(parents=True, exist_ok=True)


def _get_basic_logging_config(config: Dict[str, Any], verbose: bool) -> Dict[str, Any]:
    """
    Get basic logging configuration
    """
    log_level = config.get('logging', {}).get('level', 'INFO')
    if verbose:
        log_level = 'DEBUG'

    return {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'standard': {
                'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            },
        },
        'handlers': {
            'console': {
                'class': 'logging.StreamHandler',
                'formatter': 'standard',
                'level': log_level,
            },
            'file': {
                'class': 'logging.FileHandler',
                'filename': config.get('logging', {}).get('file', 'logs/app.log'),
                'formatter': 'standard',
                'level': log_level,
                'encoding': 'utf-8',
            },
        },
        'root': {
            'handlers': ['console', 'file'],
            'level': log_level,
        },
    }