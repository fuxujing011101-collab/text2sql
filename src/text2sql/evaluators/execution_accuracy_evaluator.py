# -*- coding: utf-8 -*-
"""
执行准确性(Execution Accuracy, EX)评估器
用于运行SQL查询并比较执行结果是否一致
"""

import pymysql
import pandas as pd
import hashlib
import json
from typing import List, Dict, Any, Optional, Tuple
from config.database_config import DATABASE_CONFIG
from ..core.evaluation_framework import BaseEvaluator


class ExecutionAccuracyEvaluator(BaseEvaluator):
    """执行准确性评估器"""
    
    def __init__(self, db_config: Dict = None, timeout: int = 30, max_rows: int = 1000):
        """
        初始化评估器
        
        Args:
            db_config: 数据库配置字典
            timeout: SQL执行超时时间（秒）
            max_rows: 最大返回行数
        """
        super().__init__("Execution Accuracy")
        self.db_config = db_config or DATABASE_CONFIG
        self.timeout = timeout
        self.max_rows = max_rows
        self.connection = None
    
    def evaluate(self, expected_sql: str, actual_sql: str, question: str = None) -> Dict[str, Any]:
        """
        评估SQL的执行准确性
        
        Args:
            expected_sql: 期望的SQL语句
            actual_sql: 实际生成的SQL语句
            question: 自然语言问题（可选）
            
        Returns:
            评估结果字典
        """
        # 执行准确性评估
        result = self.execution_accuracy(actual_sql, expected_sql)
        
        # 计算分数
        score = 1.0 if result['execution_match'] else 0.0
        
        # 添加详细信息
        details = f"执行匹配: {'是' if result['execution_match'] else '否'}"
        if result['expected_success'] and result['predicted_success']:
            expected_rows = result['result_comparison']['expected_rows']
            predicted_rows = result['result_comparison']['predicted_rows']
            details += f", 期望行数: {expected_rows}, 实际行数: {predicted_rows}"
        elif not result['expected_success']:
            details += f", 期望SQL执行失败: {result['expected_error']}"
        elif not result['predicted_success']:
            details += f", 实际SQL执行失败: {result['predicted_error']}"
        
        return {
            'score': score,
            'execution_match': result['execution_match'],
            'expected_success': result['expected_success'],
            'predicted_success': result['predicted_success'],
            'expected_error': result['expected_error'],
            'predicted_error': result['predicted_error'],
            'result_comparison': result['result_comparison'],
            'details': details
        }
    
    def connect_database(self) -> bool:
        """
        连接数据库
        
        Returns:
            连接是否成功
        """
        try:
            self.connection = pymysql.connect(
                host=self.db_config['host'],
                port=self.db_config['port'],
                user=self.db_config['username'],
                password=self.db_config['password'],
                database=self.db_config['database'],
                charset=self.db_config.get('charset', 'utf8mb4'),
                autocommit=self.db_config.get('autocommit', True),
                connect_timeout=self.timeout,
                read_timeout=self.timeout,
                write_timeout=self.timeout
            )
            return True
        except Exception as e:
            print(f"数据库连接失败: {e}")
            return False
    
    def close_connection(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            self.connection = None
    
    def execute_sql(self, sql: str) -> Tuple[bool, Any, str]:
        """
        执行SQL查询
        
        Args:
            sql: SQL查询语句
            
        Returns:
            (是否成功, 查询结果, 错误信息)
        """
        if not self.connection:
            if not self.connect_database():
                return False, None, "数据库连接失败"
        
        try:
            # 清理SQL语句
            sql = sql.strip()
            if not sql:
                return False, None, "SQL语句为空"
            
            # 确保SQL语句以分号结尾（如果没有的话）
            if not sql.endswith(';'):
                sql += ';'
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql)
                
                # 检查是否是查询语句
                if sql.strip().upper().startswith('SELECT'):
                    # 限制返回行数
                    results = cursor.fetchmany(self.max_rows)
                    
                    # 获取列名
                    columns = [desc[0] for desc in cursor.description] if cursor.description else []
                    
                    # 转换为DataFrame便于比较
                    if results:
                        df = pd.DataFrame(results, columns=columns)
                        return True, df, ""
                    else:
                        # 空结果集
                        df = pd.DataFrame(columns=columns)
                        return True, df, ""
                else:
                    # 非查询语句（INSERT, UPDATE, DELETE等）
                    affected_rows = cursor.rowcount
                    return True, {"affected_rows": affected_rows}, ""
                    
        except pymysql.Error as e:
            error_msg = f"MySQL错误: {e}"
            return False, None, error_msg
        except Exception as e:
            error_msg = f"执行错误: {e}"
            return False, None, error_msg
    
    def normalize_result(self, result: Any) -> str:
        """
        标准化查询结果用于比较
        
        Args:
            result: 查询结果
            
        Returns:
            标准化后的结果字符串
        """
        if result is None:
            return ""
        
        if isinstance(result, pd.DataFrame):
            # 对DataFrame进行排序以确保一致性
            if not result.empty:
                # 按所有列排序
                try:
                    sorted_df = result.sort_values(by=list(result.columns)).reset_index(drop=True)
                    # 转换为JSON字符串，确保数值类型的一致性
                    return sorted_df.to_json(orient='records', default_handler=str)
                except Exception:
                    # 如果排序失败，直接转换
                    return result.to_json(orient='records', default_handler=str)
            else:
                return "[]"  # 空结果集
        
        elif isinstance(result, dict):
            # 对字典排序
            return json.dumps(result, default=str)
        
        else:
            return str(result)
    
    def compare_results(self, result1: Any, result2: Any) -> bool:
        """
        比较两个查询结果是否相等
        
        Args:
            result1: 第一个查询结果
            result2: 第二个查询结果
            
        Returns:
            结果是否相等
        """
        normalized1 = self.normalize_result(result1)
        normalized2 = self.normalize_result(result2)
        
        return normalized1 == normalized2
    
    def execution_accuracy(self, predicted_sql: str, expected_sql: str) -> Dict:
        """
        执行准确性评估
        
        Args:
            predicted_sql: 预测的SQL语句
            expected_sql: 期望的SQL语句
            
        Returns:
            评估结果字典
        """
        # 执行期望的SQL
        expected_success, expected_result, expected_error = self.execute_sql(expected_sql)
        
        # 执行预测的SQL
        predicted_success, predicted_result, predicted_error = self.execute_sql(predicted_sql)
        
        # 比较结果
        if expected_success and predicted_success:
            # 两个查询都成功执行
            results_match = self.compare_results(predicted_result, expected_result)
            
            return {
                'execution_match': results_match,
                'expected_success': True,
                'predicted_success': True,
                'expected_error': None,
                'predicted_error': None,
                'expected_result_hash': hashlib.md5(self.normalize_result(expected_result).encode()).hexdigest(),
                'predicted_result_hash': hashlib.md5(self.normalize_result(predicted_result).encode()).hexdigest(),
                'result_comparison': {
                    'expected_rows': len(expected_result) if isinstance(expected_result, pd.DataFrame) else None,
                    'predicted_rows': len(predicted_result) if isinstance(predicted_result, pd.DataFrame) else None
                }
            }
        
        elif not expected_success and not predicted_success:
            # 两个查询都失败了，比较错误类型
            return {
                'execution_match': True,  # 都失败可以认为是匹配的
                'expected_success': False,
                'predicted_success': False,
                'expected_error': expected_error,
                'predicted_error': predicted_error,
                'expected_result_hash': None,
                'predicted_result_hash': None,
                'result_comparison': None
            }
        
        else:
            # 一个成功一个失败
            return {
                'execution_match': False,
                'expected_success': expected_success,
                'predicted_success': predicted_success,
                'expected_error': expected_error,
                'predicted_error': predicted_error,
                'expected_result_hash': hashlib.md5(self.normalize_result(expected_result).encode()).hexdigest() if expected_success else None,
                'predicted_result_hash': hashlib.md5(self.normalize_result(predicted_result).encode()).hexdigest() if predicted_success else None,
                'result_comparison': None
            }
    
    def evaluate_batch(self, predictions: List[str], expectations: List[str]) -> Dict:
        """
        批量执行准确性评估
        
        Args:
            predictions: 预测的SQL语句列表
            expectations: 期望的SQL语句列表
            
        Returns:
            评估结果字典
        """
        if len(predictions) != len(expectations):
            raise ValueError("预测结果和期望结果的数量不匹配")
        
        total_count = len(predictions)
        correct_count = 0
        results = []
        
        # 确保数据库连接
        if not self.connect_database():
            raise ConnectionError("无法连接到数据库")
        
        try:
            for i, (pred, exp) in enumerate(zip(predictions, expectations)):
                print(f"正在评估第 {i+1}/{total_count} 个查询...")
                
                eval_result = self.execution_accuracy(pred, exp)
                eval_result['index'] = i
                eval_result['predicted_sql'] = pred
                eval_result['expected_sql'] = exp
                
                if eval_result['execution_match']:
                    correct_count += 1
                
                results.append(eval_result)
        
        finally:
            self.close_connection()
        
        accuracy = correct_count / total_count if total_count > 0 else 0.0
        
        return {
            'total_count': total_count,
            'correct_count': correct_count,
            'accuracy': accuracy,
            'results': results
        }