"""
Text2SQL 评估框架

一个用于自然语言到SQL转换的评估和测试框架。
"""

__version__ = "1.0.0"
__author__ = "Text2SQL Team"

from .core.evaluation_framework import NL2SQLEvaluationFramework
from .core.database_manager import DatabaseManager
from .core.api_client import APIClient

__all__ = [
    "NL2SQLEvaluationFramework",
    "DatabaseManager", 
    "APIClient"
]