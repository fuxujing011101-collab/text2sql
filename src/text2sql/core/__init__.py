"""
核心模块

包含评估框架、数据库管理和API客户端等核心功能。
"""

from .evaluation_framework import NL2SQLEvaluationFramework
from .database_manager import DatabaseManager
from .api_client import Text2SQLAPIClient, Text2SQLAPIClient as APIClient

__all__ = [
    "NL2SQLEvaluationFramework",
    "DatabaseManager",
    "APIClient", "Text2SQLAPIClient"
]