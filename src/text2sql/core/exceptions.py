"""自定义异常定义模块。

该模块包含在核心组件之间传递的异常类型，便于在框架中统一处理
数据库连接错误或仓储层错误等问题。
"""

from __future__ import annotations


class DatabaseConnectionError(RuntimeError):
    """数据库连接失败时抛出的异常。"""


class RepositoryError(RuntimeError):
    """仓储层执行数据库操作失败时抛出的异常。"""

