"""
基础评估器类

定义所有评估器的基础接口和通用功能。
"""

from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseEvaluator(ABC):
    """评估器基类"""
    
    def __init__(self, name: str):
        self.name = name
    
    @abstractmethod
    def evaluate(self, expected_sql: str, actual_sql: str, question: str = None) -> Dict[str, Any]:
        """
        评估SQL语句
        
        Args:
            expected_sql: 期望的SQL语句
            actual_sql: 实际的SQL语句
            question: 原始问题（可选）
            
        Returns:
            评估结果字典，包含分数和详细信息
        """
        pass
    
    def __str__(self):
        return f"{self.__class__.__name__}({self.name})"
    
    def __repr__(self):
        return self.__str__()