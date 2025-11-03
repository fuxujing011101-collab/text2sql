#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
结果集相似度评估器适配器（优化版本）
使用余弦相似度和向量化技术，大幅提升性能
将ResultSetSimilarityEvaluator适配为标准的BaseEvaluator接口
"""
"""
结果集相似度评估适配器 - 优化版本
使用余弦相似度和向量化技术提升性能
"""

import warnings
from typing import Dict, Any
import pandas as pd
import pymysql
import time
from datetime import datetime
from sqlalchemy import create_engine
from urllib.parse import quote_plus
from ..core.evaluation_framework import BaseEvaluator
from .optimized_result_set_similarity import OptimizedResultSetSimilarity
import logging
from sqlalchemy import text
logger = logging.getLogger(__name__)


class ResultSetSimilarityAdapter(BaseEvaluator):
    """结果集相似度评估器适配器(优化版本)"""
    
    def __init__(self, db_config: Dict = None):
        """
        初始化适配器
        
        Args:
            db_config: 数据库配置字典
        """
        super().__init__("Result Set Similarity (Optimized)")
        self.db_config = db_config
        self.connection = None
        self.engine = None  # SQLAlchemy引擎
        
        # 初始化优化的相似度计算器
        self.similarity_calculator = OptimizedResultSetSimilarity(
            use_tfidf=True,
            max_features=5000,
            ngram_range=(1, 2),
            normalize_numeric=True
        )
        
        # 尝试建立数据库连接
        try:
            if db_config:
                self._connect_to_database()
                logger.info("优化版结果集相似度评估器初始化成功")
            else:
                logger.warning("未提供数据库配置，结果集相似度评估器将无法执行SQL")
        except Exception as e:
            logger.error(f"优化版结果集相似度评估器初始化失败: {e}")
            self.connection = None
            self.engine = None
    
    def _connect_to_database(self):
        """建立数据库连接"""
        if not self.db_config:
            raise ValueError("数据库配置不能为空")
        
        # 提取连接参数
        connection_params = {
            'host': self.db_config.get('host', 'localhost'),
            'port': self.db_config.get('port', 3306),
            'user': self.db_config.get('user', self.db_config.get('username')),
            'password': self.db_config.get('password'),
            'database': self.db_config.get('database'),
            'charset': 'utf8mb4',
            'autocommit': True
        }
        
        # 移除None值
        connection_params = {k: v for k, v in connection_params.items() if v is not None}
        
        # 创建pymysql连接（保持向后兼容）
        self.connection = pymysql.connect(**connection_params)
        
        # 创建SQLAlchemy引擎（用于pandas）
        user = connection_params['user']
        password = connection_params['password']
        host = connection_params['host']
        port = connection_params['port']
        database = connection_params['database']
        
        # 对用户名和密码进行URL编码以处理特殊字符
        encoded_user = quote_plus(str(user))
        encoded_password = quote_plus(str(password))
        
        # 构建SQLAlchemy连接字符串
        connection_string = f"mysql+pymysql://{encoded_user}:{encoded_password}@{host}:{port}/{database}?charset=utf8mb4"
        self.engine = create_engine(connection_string, echo=False)
        
        logger.info(f"数据库连接成功: {connection_params['host']}:{connection_params['port']}")
        logger.info("SQLAlchemy引擎创建成功")
    
    def _execute_sql_safely(self, sql: str) -> tuple[pd.DataFrame, bool, str]:
        """
        安全执行SQL查询
        
        Args:
            sql: SQL查询语句
            
        Returns:
            tuple: (DataFrame, 是否成功, 错误信息)
        """
        if not self.engine:
            return None, False, "数据库引擎未建立"
        
        try:
            # 使用SQLAlchemy引擎执行SQL，避免pandas警告
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy connectable")
                df = pd.read_sql(text(sql), self.engine)
            return df, True, ""
        except Exception as e:
            error_msg = str(e)
            logger.warning(f"SQL执行失败: {error_msg}")
            return None, False, error_msg
    
    def evaluate(self, expected_sql: str, actual_sql: str, question: str = None) -> Dict[str, Any]:
        """
        评估SQL的结果集相似度(使用优化算法)
        
        Args:
            expected_sql: 期望的SQL语句
            actual_sql: 实际生成的SQL语句
            question: 自然语言问题(可选)
            
        Returns:
            Dict: 包含相似度评估结果的字典
        """
        start_time = time.time()
        
        # 默认返回结果
        default_result = {
            'score': 0.0,
            'exact_match': False,
            'result_set_similarity': 0.0,
            'structure_similarity': 0.0,
            'content_similarity': 0.0,
            'cosine_similarity': 0.0,
            'details': {
                'execution_success': {'expected': False, 'actual': False},
                'error_messages': {'expected': '', 'actual': ''},
                'evaluation_time': datetime.now().isoformat(),
                'performance': {'execution_time': 0.0}
            }
        }
        
        if not self.engine:
            default_result['error'] = '数据库引擎未建立'
            default_result['details']['error_messages'] = {
                'expected': '数据库引擎未建立', 
                'actual': '数据库引擎未建立'
            }
            return default_result
        
        try:
            # 执行期望SQL
            expect_df, expect_success, expect_error = self._execute_sql_safely(expected_sql)
            
            # 执行实际SQL
            actual_df, actual_success, actual_error = self._execute_sql_safely(actual_sql)
            
            # 更新执行状态
            default_result['details']['execution_success'] = {
                'expected': expect_success,
                'actual': actual_success
            }
            default_result['details']['error_messages'] = {
                'expected': expect_error,
                'actual': actual_error
            }
            
            # 如果两个SQL都执行成功，计算相似度
            if expect_success and actual_success:
                # 使用优化的相似度计算器
                similarity_result = self.similarity_calculator.calculate_similarity(
                    expect_df, actual_df
                )
                
                # 检查是否完全匹配
                exact_match = self._check_exact_match(expect_df, actual_df)
                
                # 更新结果
                default_result.update({
                    'score': similarity_result['overall_similarity'],
                    'exact_match': exact_match,
                    'result_set_similarity': similarity_result['overall_similarity'],
                    'structure_similarity': similarity_result['structure_similarity'],
                    'content_similarity': similarity_result['content_similarity'],
                    'cosine_similarity': similarity_result['cosine_similarity']
                })
                
                # 添加详细信息
                default_result['details'].update({
                    'expect_result_shape': expect_df.shape if expect_df is not None else None,
                    'actual_result_shape': actual_df.shape if actual_df is not None else None,
                    'similarity_details': similarity_result.get('details', {}),
                    'column_similarity': similarity_result.get('column_similarity', 0.0),
                    'row_count_similarity': similarity_result.get('row_count_similarity', 0.0)
                })
                
                logger.info(f"相似度评估完成: {similarity_result['overall_similarity']:.4f}")
            
            else:
                # 如果有SQL执行失败，记录错误
                if not expect_success:
                    logger.warning(f"期望SQL执行失败: {expect_error}")
                if not actual_success:
                    logger.warning(f"实际SQL执行失败: {actual_error}")
            
            # 记录性能信息
            execution_time = time.time() - start_time
            default_result['details']['performance'] = {
                'execution_time': round(execution_time, 4),
                'method': 'optimized_cosine_similarity'
            }
            default_result['details']['evaluation_time'] = datetime.now().isoformat()
            
            return default_result
            
        except Exception as e:
            logger.error(f"结果集相似度评估失败: {e}")
            execution_time = time.time() - start_time
            default_result.update({
                'error': str(e),
                'details': {
                    'execution_success': {'expected': False, 'actual': False},
                    'error_messages': {'expected': str(e), 'actual': str(e)},
                    'evaluation_time': datetime.now().isoformat(),
                    'performance': {'execution_time': round(execution_time, 4)}
                }
            })
            return default_result
    
    def _check_exact_match(self, expect_df: pd.DataFrame, actual_df: pd.DataFrame) -> bool:
        """
        检查两个DataFrame是否完全匹配
        
        Args:
            expect_df: 期望的DataFrame
            actual_df: 实际的DataFrame
            
        Returns:
            是否完全匹配
        """
        try:
            if expect_df is None or actual_df is None:
                return False
            
            # 检查形状
            if expect_df.shape != actual_df.shape:
                return False
            
            # 检查列名
            if set(expect_df.columns) != set(actual_df.columns):
                return False
            
            # 按列名排序后比较
            expect_sorted = expect_df.sort_index(axis=1).sort_values(by=list(expect_df.columns)).reset_index(drop=True)
            actual_sorted = actual_df.sort_index(axis=1).sort_values(by=list(actual_df.columns)).reset_index(drop=True)
            
            return expect_sorted.equals(actual_sorted)
            
        except Exception as e:
            logger.warning(f"完全匹配检查失败: {e}")
            return False
    
    def __del__(self):
        """清理资源"""
        # 关闭pymysql连接
        if hasattr(self, 'connection') and self.connection:
            try:
                self.connection.close()
                logger.info("数据库连接已关闭")
            except Exception as e:
                logger.warning(f"关闭数据库连接时出错: {e}")
        
        # 关闭SQLAlchemy引擎
        if hasattr(self, 'engine') and self.engine:
            try:
                self.engine.dispose()
                logger.info("SQLAlchemy引擎已关闭")
            except Exception as e:
                logger.warning(f"关闭SQLAlchemy引擎时出错: {e}")
        
        # 清理相似度计算器缓存
        if hasattr(self, 'similarity_calculator'):
            self.similarity_calculator.clear_cache()