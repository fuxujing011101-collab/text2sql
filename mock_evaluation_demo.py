#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NL2SQL结果集相似度评估演示（模拟版本）
不需要真实数据库连接，使用模拟数据进行演示
"""

import pandas as pd
import numpy as np
import json
import re
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class MockEvaluationResult:
    """模拟评估结果数据类"""
    question: str
    expect_sql: str
    actual_sql: str
    exact_match: bool
    result_set_similarity: float
    structure_similarity: float
    content_similarity: float
    sql_complexity_score: float
    evaluation_time: datetime

class MockResultSetEvaluator:
    """模拟结果集相似度评估器"""
    
    def __init__(self):
        self.evaluation_results = []
    
    def evaluate_csv(self, csv_file_path: str) -> List[MockEvaluationResult]:
        """评估CSV文件中的所有记录"""
        logger.info(f"开始评估CSV文件: {csv_file_path}")
        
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
    
    def evaluate_single_record(self, question: str, expect_sql: str, actual_sql: str) -> MockEvaluationResult:
        """评估单条记录"""
        # 计算精确匹配
        exact_match = self.calculate_exact_match(expect_sql, actual_sql)
        
        # 计算结构相似度
        structure_similarity = self.calculate_structure_similarity(expect_sql, actual_sql)
        
        # 模拟结果集相似度（基于SQL相似度）
        result_set_similarity = self.simulate_result_set_similarity(expect_sql, actual_sql, structure_similarity)
        
        # 模拟内容相似度
        content_similarity = self.simulate_content_similarity(expect_sql, actual_sql)
        
        # 计算SQL复杂度分数
        sql_complexity_score = self.calculate_sql_complexity(expect_sql, actual_sql)
        
        return MockEvaluationResult(
            question=question,
            expect_sql=expect_sql,
            actual_sql=actual_sql,
            exact_match=exact_match,
            result_set_similarity=result_set_similarity,
            structure_similarity=structure_similarity,
            content_similarity=content_similarity,
            sql_complexity_score=sql_complexity_score,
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
        
        keyword_similarity = len(common_keywords) / len(all_keywords) if all_keywords else 0.0
        
        # 提取表名和字段名
        expect_tables = self.extract_table_names(expect_sql)
        actual_tables = self.extract_table_names(actual_sql)
        
        expect_columns = self.extract_column_names(expect_sql)
        actual_columns = self.extract_column_names(actual_sql)
        
        # 计算表名相似度
        table_similarity = 0.0
        if expect_tables or actual_tables:
            common_tables = expect_tables & actual_tables
            all_tables = expect_tables | actual_tables
            table_similarity = len(common_tables) / len(all_tables) if all_tables else 0.0
        
        # 计算字段名相似度
        column_similarity = 0.0
        if expect_columns or actual_columns:
            common_columns = expect_columns & actual_columns
            all_columns = expect_columns | actual_columns
            column_similarity = len(common_columns) / len(all_columns) if all_columns else 0.0
        
        # 综合结构相似度
        structure_similarity = (keyword_similarity * 0.4 + table_similarity * 0.3 + column_similarity * 0.3)
        return round(structure_similarity, 4)
    
    def extract_sql_keywords(self, sql: str) -> set:
        """提取SQL关键字"""
        sql = sql.upper()
        keywords = set()
        
        # SQL关键字模式
        patterns = [
            r'\bSELECT\b', r'\bFROM\b', r'\bWHERE\b', r'\bJOIN\b', r'\bINNER JOIN\b',
            r'\bLEFT JOIN\b', r'\bRIGHT JOIN\b', r'\bGROUP BY\b', r'\bORDER BY\b',
            r'\bHAVING\b', r'\bLIMIT\b', r'\bUNION\b', r'\bCOUNT\b', r'\bSUM\b',
            r'\bAVG\b', r'\bMAX\b', r'\bMIN\b', r'\bDISTINCT\b', r'\bDATE_FORMAT\b',
            r'\bDATE_SUB\b', r'\bCURDATE\b', r'\bCURRENT_DATE\b'
        ]
        
        for pattern in patterns:
            if re.search(pattern, sql):
                keywords.add(pattern.strip(r'\b'))
        
        return keywords
    
    def extract_table_names(self, sql: str) -> set:
        """提取表名"""
        # 简单的表名提取（FROM和JOIN后的表名）
        tables = set()
        
        # FROM子句
        from_pattern = r'\bFROM\s+(\w+)'
        from_matches = re.findall(from_pattern, sql, re.IGNORECASE)
        tables.update(from_matches)
        
        # JOIN子句
        join_pattern = r'\bJOIN\s+(\w+)'
        join_matches = re.findall(join_pattern, sql, re.IGNORECASE)
        tables.update(join_matches)
        
        return tables
    
    def extract_column_names(self, sql: str) -> set:
        """提取字段名（简化版本）"""
        columns = set()
        
        # SELECT子句中的字段
        select_pattern = r'SELECT\s+(.*?)\s+FROM'
        select_match = re.search(select_pattern, sql, re.IGNORECASE | re.DOTALL)
        
        if select_match:
            select_clause = select_match.group(1)
            # 简单处理，提取逗号分隔的字段
            fields = [field.strip() for field in select_clause.split(',')]
            for field in fields:
                # 移除AS别名
                field = re.sub(r'\s+AS\s+\w+', '', field, flags=re.IGNORECASE)
                # 提取字段名（去除函数和表前缀）
                field_name = re.sub(r'.*\.', '', field)  # 移除表前缀
                field_name = re.sub(r'\w+\(([^)]+)\)', r'\1', field_name)  # 提取函数内的字段
                if field_name and field_name != '*':
                    columns.add(field_name.strip())
        
        return columns
    
    def simulate_result_set_similarity(self, expect_sql: str, actual_sql: str, structure_similarity: float) -> float:
        """模拟结果集相似度"""
        # 基于结构相似度和一些启发式规则
        base_similarity = structure_similarity
        
        # 如果SQL完全相同，结果集相似度为1
        if self.normalize_sql(expect_sql) == self.normalize_sql(actual_sql):
            return 1.0
        
        # 检查关键差异
        expect_norm = self.normalize_sql(expect_sql)
        actual_norm = self.normalize_sql(actual_sql)
        
        # 如果只是字段顺序或别名不同，相似度较高
        if self.are_semantically_similar(expect_norm, actual_norm):
            return max(0.85, base_similarity)
        
        # 如果有重要的WHERE条件差异，相似度降低
        if self.has_significant_where_difference(expect_sql, actual_sql):
            base_similarity *= 0.7
        
        # 如果有ORDER BY差异，轻微影响
        if self.has_order_by_difference(expect_sql, actual_sql):
            base_similarity *= 0.9
        
        # 添加一些随机性来模拟真实情况
        noise = np.random.normal(0, 0.05)  # 小的随机噪声
        result_similarity = max(0.0, min(1.0, base_similarity + noise))
        
        return round(result_similarity, 4)
    
    def are_semantically_similar(self, sql1: str, sql2: str) -> bool:
        """检查两个SQL是否语义相似"""
        # 移除空格和标点符号进行比较
        clean1 = re.sub(r'[^\w]', '', sql1)
        clean2 = re.sub(r'[^\w]', '', sql2)
        
        # 计算字符级别的相似度
        similarity = self.string_similarity(clean1, clean2)
        return similarity > 0.8
    
    def has_significant_where_difference(self, sql1: str, sql2: str) -> bool:
        """检查是否有重要的WHERE条件差异"""
        where1 = self.extract_where_clause(sql1)
        where2 = self.extract_where_clause(sql2)
        
        if not where1 and not where2:
            return False
        if not where1 or not where2:
            return True
        
        # 简单比较WHERE子句
        return self.normalize_sql(where1) != self.normalize_sql(where2)
    
    def has_order_by_difference(self, sql1: str, sql2: str) -> bool:
        """检查是否有ORDER BY差异"""
        order1 = self.extract_order_by_clause(sql1)
        order2 = self.extract_order_by_clause(sql2)
        
        return order1 != order2
    
    def extract_where_clause(self, sql: str) -> str:
        """提取WHERE子句"""
        pattern = r'\bWHERE\s+(.*?)(?:\s+GROUP\s+BY|\s+ORDER\s+BY|\s+LIMIT|$)'
        match = re.search(pattern, sql, re.IGNORECASE | re.DOTALL)
        return match.group(1).strip() if match else ""
    
    def extract_order_by_clause(self, sql: str) -> str:
        """提取ORDER BY子句"""
        pattern = r'\bORDER\s+BY\s+(.*?)(?:\s+LIMIT|$)'
        match = re.search(pattern, sql, re.IGNORECASE | re.DOTALL)
        return match.group(1).strip() if match else ""
    
    def simulate_content_similarity(self, expect_sql: str, actual_sql: str) -> float:
        """模拟内容相似度"""
        # 基于SQL文本相似度
        text_similarity = self.string_similarity(expect_sql, actual_sql)
        
        # 添加一些业务逻辑
        if self.normalize_sql(expect_sql) == self.normalize_sql(actual_sql):
            return 1.0
        
        # 如果结构相似但有细微差异，内容相似度也会较高
        structure_sim = self.calculate_structure_similarity(expect_sql, actual_sql)
        content_sim = (text_similarity * 0.6 + structure_sim * 0.4)
        
        return round(content_sim, 4)
    
    def calculate_sql_complexity(self, expect_sql: str, actual_sql: str) -> float:
        """计算SQL复杂度分数"""
        def sql_complexity(sql: str) -> float:
            complexity = 0.0
            sql_upper = sql.upper()
            
            # 基础查询
            if 'SELECT' in sql_upper:
                complexity += 1.0
            
            # JOIN操作
            complexity += len(re.findall(r'\bJOIN\b', sql_upper)) * 2.0
            
            # 子查询
            complexity += len(re.findall(r'\bSELECT\b', sql_upper)) - 1
            
            # 聚合函数
            agg_functions = ['COUNT', 'SUM', 'AVG', 'MAX', 'MIN']
            for func in agg_functions:
                complexity += len(re.findall(f'\\b{func}\\b', sql_upper)) * 1.5
            
            # GROUP BY
            if 'GROUP BY' in sql_upper:
                complexity += 2.0
            
            # ORDER BY
            if 'ORDER BY' in sql_upper:
                complexity += 1.0
            
            # WHERE条件复杂度
            where_conditions = len(re.findall(r'\bAND\b|\bOR\b', sql_upper))
            complexity += where_conditions * 0.5
            
            return complexity
        
        expect_complexity = sql_complexity(expect_sql)
        actual_complexity = sql_complexity(actual_sql)
        
        # 返回平均复杂度
        avg_complexity = (expect_complexity + actual_complexity) / 2
        return round(avg_complexity, 2)
    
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
    
    def generate_report(self, output_file: str = None) -> Dict[str, Any]:
        """生成评估报告"""
        if not self.evaluation_results:
            return {"error": "没有评估结果"}
        
        # 统计信息
        total_count = len(self.evaluation_results)
        exact_match_count = sum(1 for r in self.evaluation_results if r.exact_match)
        
        # 相似度统计
        result_similarities = [r.result_set_similarity for r in self.evaluation_results]
        structure_similarities = [r.structure_similarity for r in self.evaluation_results]
        content_similarities = [r.content_similarity for r in self.evaluation_results]
        complexity_scores = [r.sql_complexity_score for r in self.evaluation_results]
        
        # 分类统计
        high_similarity_count = sum(1 for s in result_similarities if s >= 0.8)
        medium_similarity_count = sum(1 for s in result_similarities if 0.5 <= s < 0.8)
        low_similarity_count = sum(1 for s in result_similarities if s < 0.5)
        
        report = {
            "evaluation_summary": {
                "total_records": total_count,
                "exact_match_count": exact_match_count,
                "exact_match_rate": round(exact_match_count / total_count, 4),
                "average_result_set_similarity": round(np.mean(result_similarities), 4),
                "average_structure_similarity": round(np.mean(structure_similarities), 4),
                "average_content_similarity": round(np.mean(content_similarities), 4),
                "average_sql_complexity": round(np.mean(complexity_scores), 2),
                "similarity_distribution": {
                    "high_similarity_count": high_similarity_count,
                    "medium_similarity_count": medium_similarity_count,
                    "low_similarity_count": low_similarity_count,
                    "high_similarity_rate": round(high_similarity_count / total_count, 4),
                    "medium_similarity_rate": round(medium_similarity_count / total_count, 4),
                    "low_similarity_rate": round(low_similarity_count / total_count, 4)
                }
            },
            "detailed_results": []
        }
        
        # 详细结果
        for i, result in enumerate(self.evaluation_results):
            # 分类相似度等级
            similarity_level = "高"
            if result.result_set_similarity < 0.5:
                similarity_level = "低"
            elif result.result_set_similarity < 0.8:
                similarity_level = "中"
            
            detail = {
                "record_id": i + 1,
                "question": result.question,
                "expect_sql": result.expect_sql,
                "actual_sql": result.actual_sql,
                "exact_match": result.exact_match,
                "result_set_similarity": result.result_set_similarity,
                "structure_similarity": result.structure_similarity,
                "content_similarity": result.content_similarity,
                "sql_complexity_score": result.sql_complexity_score,
                "similarity_level": similarity_level,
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
    # 创建模拟评估器
    evaluator = MockResultSetEvaluator()
    
    # 评估CSV文件
    csv_file = r"e:\WorkSpace\text2sql\example\test.csv"
    results = evaluator.evaluate_csv(csv_file)
    
    # 生成报告
    report = evaluator.generate_report("mock_evaluation_report.json")
    
    # 打印摘要
    print("\n" + "="*60)
    print("🔍 NL2SQL结果集相似度评估报告 (模拟版本)")
    print("="*60)
    
    summary = report['evaluation_summary']
    print(f"📊 总记录数: {summary['total_records']}")
    print(f"✅ 精确匹配: {summary['exact_match_count']} 条 ({summary['exact_match_rate']:.2%})")
    print(f"📈 平均结果集相似度: {summary['average_result_set_similarity']:.4f}")
    print(f"🏗️  平均结构相似度: {summary['average_structure_similarity']:.4f}")
    print(f"📝 平均内容相似度: {summary['average_content_similarity']:.4f}")
    print(f"🔧 平均SQL复杂度: {summary['average_sql_complexity']:.2f}")
    
    print("\n📊 相似度分布:")
    dist = summary['similarity_distribution']
    print(f"   🟢 高相似度 (≥0.8): {dist['high_similarity_count']} 条 ({dist['high_similarity_rate']:.2%})")
    print(f"   🟡 中等相似度 (0.5-0.8): {dist['medium_similarity_count']} 条 ({dist['medium_similarity_rate']:.2%})")
    print(f"   🔴 低相似度 (<0.5): {dist['low_similarity_count']} 条 ({dist['low_similarity_rate']:.2%})")
    
    print("\n📋 详细分析:")
    for i, detail in enumerate(report['detailed_results'][:5]):  # 只显示前5条
        print(f"\n   记录 {detail['record_id']}: {detail['similarity_level']}相似度")
        print(f"   问题: {detail['question'][:50]}...")
        print(f"   结果集相似度: {detail['result_set_similarity']:.4f}")
        print(f"   结构相似度: {detail['structure_similarity']:.4f}")
        print(f"   精确匹配: {'是' if detail['exact_match'] else '否'}")
    
    if len(report['detailed_results']) > 5:
        print(f"\n   ... 还有 {len(report['detailed_results']) - 5} 条记录")
    
    print(f"\n💾 详细报告已保存到: mock_evaluation_report.json")
    print("="*60)

if __name__ == "__main__":
    main()