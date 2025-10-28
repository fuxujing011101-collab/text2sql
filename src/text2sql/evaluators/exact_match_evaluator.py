# -*- coding: utf-8 -*-
"""
精确匹配(Exact Match, EM)评估器
用于比较模型生成的SQL查询与标准答案是否完全一致
"""

import re
import difflib
from typing import List, Dict, Tuple, Any
from ..core.evaluation_framework import BaseEvaluator
from ..utils.helpers import normalize_sql


class ExactMatchEvaluator(BaseEvaluator):
    """精确匹配评估器"""
    
    def __init__(self, case_sensitive: bool = False, normalize_whitespace: bool = True):
        """
        初始化评估器
        
        Args:
            case_sensitive: 是否区分大小写
            normalize_whitespace: 是否标准化空白字符
        """
        super().__init__("Exact Match")
        self.case_sensitive = case_sensitive
        self.normalize_whitespace = normalize_whitespace
    
    def evaluate(self, expected_sql: str, actual_sql: str, question: str = None) -> Dict[str, Any]:
        """
        评估SQL的精确匹配程度
        
        Args:
            expected_sql: 期望的SQL语句
            actual_sql: 实际生成的SQL语句
            question: 自然语言问题（可选）
            
        Returns:
            评估结果字典
        """
        # 标准化SQL语句
        normalized_expected = self.normalize_sql(expected_sql)
        normalized_actual = self.normalize_sql(actual_sql)
        
        # 计算精确匹配
        exact_match = normalized_expected == normalized_actual
        
        # 计算字符串相似度
        similarity = self._calculate_similarity(normalized_expected, normalized_actual)
        
        # 计算词汇级别的匹配度
        token_similarity = self._calculate_token_similarity(normalized_expected, normalized_actual)
        
        # 分析差异
        differences = self.get_mismatch_details(actual_sql, expected_sql)
        
        return {
            'score': 1.0 if exact_match else similarity,
            'exact_match': exact_match,
            'string_similarity': similarity,
            'token_similarity': token_similarity,
            'differences': differences,
            'details': f"精确匹配: {'是' if exact_match else '否'}, 相似度: {similarity:.4f}"
        }
    
    def _calculate_similarity(self, sql1: str, sql2: str) -> float:
        """计算两个SQL语句的字符串相似度"""
        if not sql1 and not sql2:
            return 1.0
        if not sql1 or not sql2:
            return 0.0
            
        # 使用SequenceMatcher计算相似度
        matcher = difflib.SequenceMatcher(None, sql1, sql2)
        return matcher.ratio()
    
    def _calculate_token_similarity(self, sql1: str, sql2: str) -> float:
        """计算词汇级别的相似度"""
        if not sql1 and not sql2:
            return 1.0
        if not sql1 or not sql2:
            return 0.0
        
        # 分词
        tokens1 = self._tokenize_sql(sql1)
        tokens2 = self._tokenize_sql(sql2)
        
        if not tokens1 and not tokens2:
            return 1.0
        if not tokens1 or not tokens2:
            return 0.0
        
        # 计算交集和并集
        set1 = set(tokens1)
        set2 = set(tokens2)
        
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        
        return intersection / union if union > 0 else 0.0
    
    def _tokenize_sql(self, sql: str) -> list:
        """SQL语句分词"""
        # 使用正则表达式分词，保留SQL关键字、标识符、操作符等
        tokens = re.findall(r'\w+|[^\w\s]', sql)
        return [token.upper() for token in tokens if token.strip()]
    
    def normalize_sql(self, sql: str) -> str:
        """
        标准化SQL语句
        
        Args:
            sql: 原始SQL语句
            
        Returns:
            标准化后的SQL语句
        """
        if not sql:
            return ""
        
        # 移除首尾空白
        normalized = sql.strip()
        
        # 标准化空白字符
        if self.normalize_whitespace:
            # 将多个空白字符替换为单个空格
            normalized = re.sub(r'\s+', ' ', normalized)
            # 移除逗号前后的多余空格
            normalized = re.sub(r'\s*,\s*', ', ', normalized)
            # 移除括号内外的多余空格
            normalized = re.sub(r'\s*\(\s*', '(', normalized)
            normalized = re.sub(r'\s*\)\s*', ')', normalized)
            # 移除操作符前后的多余空格
            normalized = re.sub(r'\s*=\s*', ' = ', normalized)
            normalized = re.sub(r'\s*>\s*', ' > ', normalized)
            normalized = re.sub(r'\s*<\s*', ' < ', normalized)
            normalized = re.sub(r'\s*>=\s*', ' >= ', normalized)
            normalized = re.sub(r'\s*<=\s*', ' <= ', normalized)
        
        # 处理大小写
        if not self.case_sensitive:
            # 保留字符串字面量的大小写，只转换SQL关键字
            normalized = self.normalize_sql_keywords(normalized)
        
        return normalized
    
    def normalize_sql_keywords(self, sql: str) -> str:
        """
        标准化SQL关键字的大小写
        
        Args:
            sql: SQL语句
            
        Returns:
            关键字标准化后的SQL语句
        """
        # SQL关键字列表
        keywords = [
            'SELECT', 'FROM', 'WHERE', 'ORDER', 'BY', 'GROUP', 'HAVING',
            'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'DROP', 'ALTER',
            'AND', 'OR', 'NOT', 'IN', 'EXISTS', 'BETWEEN', 'LIKE',
            'IS', 'NULL', 'AS', 'ON', 'JOIN', 'LEFT', 'RIGHT', 'INNER',
            'OUTER', 'UNION', 'ALL', 'DISTINCT', 'COUNT', 'SUM', 'AVG',
            'MAX', 'MIN', 'DATE_SUB', 'CURDATE', 'INTERVAL', 'MONTH',
            'DESC', 'ASC', 'LIMIT', 'OFFSET'
        ]
        
        result = sql
        for keyword in keywords:
            # 使用正则表达式匹配完整的单词
            pattern = r'\b' + re.escape(keyword.lower()) + r'\b'
            result = re.sub(pattern, keyword, result, flags=re.IGNORECASE)
        
        return result
    
    def exact_match(self, predicted_sql: str, expected_sql: str) -> bool:
        """
        执行精确匹配比较
        
        Args:
            predicted_sql: 预测的SQL语句
            expected_sql: 期望的SQL语句
            
        Returns:
            是否精确匹配
        """
        normalized_predicted = self.normalize_sql(predicted_sql)
        normalized_expected = self.normalize_sql(expected_sql)
        
        return normalized_predicted == normalized_expected
    
    def evaluate_batch(self, predictions: List[str], expectations: List[str]) -> Dict:
        """
        批量评估精确匹配
        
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
        
        for i, (pred, exp) in enumerate(zip(predictions, expectations)):
            is_match = self.exact_match(pred, exp)
            if is_match:
                correct_count += 1
            
            results.append({
                'index': i,
                'predicted_sql': pred,
                'expected_sql': exp,
                'normalized_predicted': self.normalize_sql(pred),
                'normalized_expected': self.normalize_sql(exp),
                'exact_match': is_match
            })
        
        accuracy = correct_count / total_count if total_count > 0 else 0.0
        
        return {
            'total_count': total_count,
            'correct_count': correct_count,
            'accuracy': accuracy,
            'results': results
        }
    
    def get_mismatch_details(self, predicted_sql: str, expected_sql: str) -> Dict:
        """
        获取不匹配的详细信息
        
        Args:
            predicted_sql: 预测的SQL语句
            expected_sql: 期望的SQL语句
            
        Returns:
            不匹配详细信息
        """
        normalized_predicted = self.normalize_sql(predicted_sql)
        normalized_expected = self.normalize_sql(expected_sql)
        
        # 简单的差异分析
        pred_words = normalized_predicted.split()
        exp_words = normalized_expected.split()
        
        # 找出不同的词
        pred_set = set(pred_words)
        exp_set = set(exp_words)
        
        only_in_predicted = pred_set - exp_set
        only_in_expected = exp_set - pred_set
        
        return {
            'predicted_sql': predicted_sql,
            'expected_sql': expected_sql,
            'normalized_predicted': normalized_predicted,
            'normalized_expected': normalized_expected,
            'only_in_predicted': list(only_in_predicted),
            'only_in_expected': list(only_in_expected),
            'length_diff': len(normalized_predicted) - len(normalized_expected)
        }