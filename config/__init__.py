"""Configuration Module
配置模块，包含数据库、API和评估相关配置"""

from .database_config import DATABASE_CONFIG
from .api_config import DATABASE_CONFIG as API_DATABASE_CONFIG, EVALUATION_CONFIG, OUTPUT_CONFIG
from .evaluation_config import EVALUATION_CONFIG as EVAL_CONFIG

__all__ = ['DATABASE_CONFIG', 'API_DATABASE_CONFIG', 'EVALUATION_CONFIG', 'OUTPUT_CONFIG', 'EVAL_CONFIG']