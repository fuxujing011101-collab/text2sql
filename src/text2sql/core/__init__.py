"""
核心模块

包含评估框架、数据库管理和API客户端等核心功能。
"""

from .evaluation_framework import NL2SQLEvaluationFramework
from .database_manager import DatabaseManager
from .api_client import APIClient
from .repository import EvaluationRepository
from .models import (
    BatchSummary,
    EvaluationResult,
    EvaluationSample,
    EvaluatorOutcome,
)
from .exceptions import DatabaseConnectionError, RepositoryError

__all__ = [
    "NL2SQLEvaluationFramework",
    "DatabaseManager",
    "APIClient",
    "EvaluationRepository",
    "EvaluationSample",
    "EvaluationResult",
    "EvaluatorOutcome",
    "BatchSummary",
    "DatabaseConnectionError",
    "RepositoryError",
]