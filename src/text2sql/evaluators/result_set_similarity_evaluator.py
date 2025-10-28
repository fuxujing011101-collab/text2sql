#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NL2SQL结果集相似度评估框架
支持多种相似度计算方法，包括精确匹配、结构相似度、内容相似度等
"""

import pandas as pd
import numpy as np
import pymysql
import json
import hashlib
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import re
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class EvaluationResult:
    """评估结果数据类"""
    question: str
    expect_sql: str
    actual_sql: str
    exact_match: bool
    result_set_similarity: float
    structure_similarity: float
    content_similarity: float
    execution_success: Dict[str, bool]
    error_messages: Dict[str, str]
    expect_result: Optional[pd.DataFrame]
    actual_result: Optional[pd.DataFrame]
    evaluation_time: datetime

class DatabaseConnector:
    """数据库连接器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.connection = None
    
    def connect(self) -> bool:
        """建立数据库连接"""
        try:
            self.connection = pymysql.connect(
                host=self.config.get('host', 'localhost'),
                port=self.config.get('port', 3306),
                user=self.config.get('user', 'root'),
                password=self.config.get('password', ''),
                database=self.config.get('database', 'test'),
                charset='utf8mb4',
                autocommit=True
            )
            return True
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            return False
    
    def execute_sql(self, sql: str) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        """执行SQL查询"""
        if not self.connection:
            return None, "数据库未连接"
        
        try:
            # 清理SQL语句
            sql = self.clean_sql(sql)
            
            # 只允许SELECT语句
            if not sql.strip().upper().startswith('SELECT'):
                return None, "只允许执行SELECT语句"
            
            # 执行查询
            result = pd.read_sql(sql, self.connection)
            return result, None
            
        except Exception as e:
            error_msg = f"SQL执行错误: {str(e)}"
            logger.error(error_msg)
            return None, error_msg
    
    def clean_sql(self, sql: str) -> str:
        """清理SQL语句"""
        # 移除多余的空白字符和换行符
        sql = re.sub(r'\s+', ' ', sql.strip())
        # 移除末尾的分号
        sql = sql.rstrip(';')
        return sql
    
    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            self.connection = None

class ResultSetSimilarityEvaluator:
    """结果集相似度评估器"""
    
    def __init__(self, db_config: Dict[str, Any]):
        self.db_connector = DatabaseConnector(db_config)
        self.evaluation_results = []
    
    def evaluate_csv(self, csv_file_path: str) -> List[EvaluationResult]:
        """评估CSV文件中的所有记录"""
        logger.info(f"开始评估CSV文件: {csv_file_path}")
        
        # 连接数据库
        if not self.db_connector.connect():
            logger.error("数据库连接失败，无法进行评估")
            return []
        
        try:
            # 读取CSV文件
            df = pd.read_csv(csv_file_path, encoding='utf-8')
            logger.info(f"读取到 {len(df)} 条记录")
            
            results = []
            for index, row in df.iterrows():
                logger.info(f"评估第 {index + 1} 条记录")
                result = self.evaluate_single_record(
                    question=row['user_question'],
                    expect_sql=row['expect_sql'],
                    actual_sql=row['actual_sql']
                )
                results.append(result)
                self.evaluation_results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"评估过程中发生错误: {e}")
            return []
        finally:
            self.db_connector.close()
    
    def evaluate_single_record(self, question: str, expect_sql: str, actual_sql: str) -> EvaluationResult:
        """评估单条记录"""
        # 执行期望SQL
        expect_result, expect_error = self.db_connector.execute_sql(expect_sql)
        expect_success = expect_result is not None
        
        # 执行实际SQL
        actual_result, actual_error = self.db_connector.execute_sql(actual_sql)
        actual_success = actual_result is not None
        
        # 计算精确匹配
        exact_match = self.calculate_exact_match(expect_sql, actual_sql)
        
        # 计算结果集相似度
        result_set_similarity = 0.0
        if expect_success and actual_success:
            result_set_similarity = self.calculate_result_set_similarity(expect_result, actual_result)
        
        # 计算结构相似度
        structure_similarity = self.calculate_structure_similarity(expect_sql, actual_sql)
        
        # 计算内容相似度
        content_similarity = 0.0
        if expect_success and actual_success:
            content_similarity = self.calculate_content_similarity(expect_result, actual_result)
        
        return EvaluationResult(
            question=question,
            expect_sql=expect_sql,
            actual_sql=actual_sql,
            exact_match=exact_match,
            result_set_similarity=result_set_similarity,
            structure_similarity=structure_similarity,
            content_similarity=content_similarity,
            execution_success={
                'expect': expect_success,
                'actual': actual_success
            },
            error_messages={
                'expect': expect_error or '',
                'actual': actual_error or ''
            },
            expect_result=expect_result,
            actual_result=actual_result,
            evaluation_time=datetime.now()
        )
    
    def calculate_exact_match(self, expect_sql: str, actual_sql: str) -> bool:
        """计算精确匹配"""
        # 标准化SQL语句
        expect_normalized = self.normalize_sql(expect_sql)
        actual_normalized = self.normalize_sql(actual_sql)
        return expect_normalized == actual_normalized
    
    def normalize_sql(self, sql: str) -> str:
        """标准化SQL语句"""
        # 转换为小写
        sql = sql.lower()
        # 移除多余空白
        sql = re.sub(r'\s+', ' ', sql.strip())
        # 移除分号
        sql = sql.rstrip(';')
        return sql
    
    def calculate_result_set_similarity(self, expect_df: pd.DataFrame, actual_df: pd.DataFrame) -> float:
        """计算结果集相似度"""
        if expect_df is None or actual_df is None:
            return 0.0
        
        # 如果两个结果集都为空
        if len(expect_df) == 0 and len(actual_df) == 0:
            return 1.0
        
        # 如果只有一个为空
        if len(expect_df) == 0 or len(actual_df) == 0:
            return 0.0
        
        # 检查列结构
        expect_cols = set(expect_df.columns)
        actual_cols = set(actual_df.columns)
        
        # 列名相似度
        col_similarity = len(expect_cols & actual_cols) / len(expect_cols | actual_cols) if expect_cols | actual_cols else 0.0
        
        # 如果列完全不同，返回0
        if col_similarity == 0:
            return 0.0
        
        # 行数相似度
        row_similarity = min(len(expect_df), len(actual_df)) / max(len(expect_df), len(actual_df))
        
        # 内容相似度（基于共同列）
        common_cols = list(expect_cols & actual_cols)
        content_similarity = 0.0
        
        if common_cols:
            try:
                # 对共同列进行比较
                expect_subset = expect_df[common_cols].fillna('')
                actual_subset = actual_df[common_cols].fillna('')
                
                # 计算每行的相似度
                similarities = []
                min_rows = min(len(expect_subset), len(actual_subset))
                
                for i in range(min_rows):
                    row_sim = self.calculate_row_similarity(
                        expect_subset.iloc[i].to_dict(),
                        actual_subset.iloc[i].to_dict()
                    )
                    similarities.append(row_sim)
                
                content_similarity = np.mean(similarities) if similarities else 0.0
                
            except Exception as e:
                logger.warning(f"内容相似度计算失败: {e}")
                content_similarity = 0.0
        
        # 综合相似度
        overall_similarity = (col_similarity * 0.3 + row_similarity * 0.3 + content_similarity * 0.4)
        return round(overall_similarity, 4)
    
    def calculate_row_similarity(self, row1: Dict, row2: Dict) -> float:
        """计算行相似度"""
        if not row1 or not row2:
            return 0.0
        
        similarities = []
        for key in row1.keys():
            if key in row2:
                val1, val2 = str(row1[key]), str(row2[key])
                if val1 == val2:
                    similarities.append(1.0)
                else:
                    # 字符串相似度
                    sim = self.string_similarity(val1, val2)
                    similarities.append(sim)
        
        return np.mean(similarities) if similarities else 0.0
    
    def string_similarity(self, s1: str, s2: str) -> float:
        """计算字符串相似度"""
        if s1 == s2:
            return 1.0
        if not s1 or not s2:
            return 0.0
        
        # 使用编辑距离计算相似度
        def levenshtein_distance(s1, s2):
            if len(s1) < len(s2):
                return levenshtein_distance(s2, s1)
            if len(s2) == 0:
                return len(s1)
            
            previous_row = list(range(len(s2) + 1))
            for i, c1 in enumerate(s1):
                current_row = [i + 1]
                for j, c2 in enumerate(s2):
                    insertions = previous_row[j + 1] + 1
                    deletions = current_row[j] + 1
                    substitutions = previous_row[j] + (c1 != c2)
                    current_row.append(min(insertions, deletions, substitutions))
                previous_row = current_row
            
            return previous_row[-1]
        
        distance = levenshtein_distance(s1, s2)
        max_len = max(len(s1), len(s2))
        return 1 - (distance / max_len) if max_len > 0 else 0.0
    
    def calculate_structure_similarity(self, expect_sql: str, actual_sql: str) -> float:
        """计算SQL结构相似度"""
        # 提取SQL关键字
        expect_keywords = self.extract_sql_keywords(expect_sql)
        actual_keywords = self.extract_sql_keywords(actual_sql)
        
        # 计算关键字相似度
        if not expect_keywords and not actual_keywords:
            return 1.0
        if not expect_keywords or not actual_keywords:
            return 0.0
        
        common_keywords = expect_keywords & actual_keywords
        all_keywords = expect_keywords | actual_keywords
        
        return len(common_keywords) / len(all_keywords) if all_keywords else 0.0
    
    def extract_sql_keywords(self, sql: str) -> set:
        """提取SQL关键字"""
        sql = sql.upper()
        keywords = set()
        
        # SQL关键字模式
        patterns = [
            r'\bSELECT\b', r'\bFROM\b', r'\bWHERE\b', r'\bJOIN\b', r'\bINNER JOIN\b',
            r'\bLEFT JOIN\b', r'\bRIGHT JOIN\b', r'\bGROUP BY\b', r'\bORDER BY\b',
            r'\bHAVING\b', r'\bLIMIT\b', r'\bUNION\b', r'\bCOUNT\b', r'\bSUM\b',
            r'\bAVG\b', r'\bMAX\b', r'\bMIN\b', r'\bDISTINCT\b'
        ]
        
        for pattern in patterns:
            if re.search(pattern, sql):
                keywords.add(pattern.strip(r'\b'))
        
        return keywords
    
    def calculate_content_similarity(self, expect_df: pd.DataFrame, actual_df: pd.DataFrame) -> float:
        """计算内容相似度"""
        if expect_df is None or actual_df is None:
            return 0.0
        
        # 转换为字符串进行比较
        expect_str = expect_df.to_string()
        actual_str = actual_df.to_string()
        
        return self.string_similarity(expect_str, actual_str)
    
    def generate_report(self, output_file: str = None) -> Dict[str, Any]:
        """生成评估报告"""
        if not self.evaluation_results:
            return {"error": "没有评估结果"}
        
        # 统计信息
        total_count = len(self.evaluation_results)
        exact_match_count = sum(1 for r in self.evaluation_results if r.exact_match)
        execution_success_count = sum(1 for r in self.evaluation_results 
                                    if r.execution_success['expect'] and r.execution_success['actual'])
        
        # 相似度统计
        result_similarities = [r.result_set_similarity for r in self.evaluation_results]
        structure_similarities = [r.structure_similarity for r in self.evaluation_results]
        content_similarities = [r.content_similarity for r in self.evaluation_results]
        
        report = {
            "evaluation_summary": {
                "total_records": total_count,
                "exact_match_count": exact_match_count,
                "exact_match_rate": round(exact_match_count / total_count, 4),
                "execution_success_count": execution_success_count,
                "execution_success_rate": round(execution_success_count / total_count, 4),
                "average_result_set_similarity": round(np.mean(result_similarities), 4),
                "average_structure_similarity": round(np.mean(structure_similarities), 4),
                "average_content_similarity": round(np.mean(content_similarities), 4)
            },
            "detailed_results": []
        }
        
        # 详细结果
        for i, result in enumerate(self.evaluation_results):
            detail = {
                "record_id": i + 1,
                "question": result.question,
                "expect_sql": result.expect_sql,
                "actual_sql": result.actual_sql,
                "exact_match": result.exact_match,
                "result_set_similarity": result.result_set_similarity,
                "structure_similarity": result.structure_similarity,
                "content_similarity": result.content_similarity,
                "execution_success": result.execution_success,
                "error_messages": result.error_messages,
                "evaluation_time": result.evaluation_time.isoformat()
            }
            report["detailed_results"].append(detail)
        
        # 保存报告
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            logger.info(f"评估报告已保存到: {output_file}")
        
        return report

def main():
    """主函数"""
    # 数据库配置
    db_config = {
        'host': 'localhost',
        'port': 3306,
        'user': 'root',
        'password': 'password',
        'database': 'test_db'
    }
    
    # 创建评估器
    evaluator = ResultSetSimilarityEvaluator(db_config)
    
    # 评估CSV文件
    csv_file = r"e:\WorkSpace\text2sql\example\test.csv"
    results = evaluator.evaluate_csv(csv_file)
    
    # 生成报告
    report = evaluator.generate_report("evaluation_report_result_set.json")
    
    # 打印摘要
    print("\n=== NL2SQL结果集相似度评估报告 ===")
    print(f"总记录数: {report['evaluation_summary']['total_records']}")
    print(f"精确匹配率: {report['evaluation_summary']['exact_match_rate']:.2%}")
    print(f"执行成功率: {report['evaluation_summary']['execution_success_rate']:.2%}")
    print(f"平均结果集相似度: {report['evaluation_summary']['average_result_set_similarity']:.4f}")
    print(f"平均结构相似度: {report['evaluation_summary']['average_structure_similarity']:.4f}")
    print(f"平均内容相似度: {report['evaluation_summary']['average_content_similarity']:.4f}")

if __name__ == "__main__":
    main()