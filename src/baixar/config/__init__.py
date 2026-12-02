"""Persistent cross-platform user configuration capability."""

from baixar.config.logging import get_logger, log_file_path, setup_logging
from baixar.config.ssl_ctx import default_ssl_context
from baixar.config.store import AppConfig, config_file_path, load_config, save_config

__all__ = [
    "AppConfig",
    "config_file_path",
    "default_ssl_context",
    "get_logger",
    "load_config",
    "log_file_path",
    "save_config",
    "setup_logging",
]
