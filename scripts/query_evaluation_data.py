#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从数据库查询评估数据并生成报告数据
"""

import os
import sys
import json
import psycopg2
import psycopg2.extras
from datetime import datetime
from typing import Dict, List, Any

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from config.database_config import DATABASE_CONFIG


class EvaluationDataQuery:
    """评估数据查询器"""
    
    def __init__(self):
        """初始化数据库连接"""
        self.connection = None
        self.connect_to_database()
    
    def connect_to_database(self):
        """连接到数据库"""
        try:
            self.connection = psycopg2.connect(
                host=DATABASE_CONFIG['host'],
                port=DATABASE_CONFIG['port'],
                user=DATABASE_CONFIG['user'],
                password=DATABASE_CONFIG['password'],
                database=DATABASE_CONFIG['database']
            )
            print(f"成功连接到数据库: {DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}")
        except Exception as e:
            print(f"数据库连接失败: {e}")
            sys.exit(1)
    
    def query_evaluation_records(self) -> List[Dict[str, Any]]:
        """查询评估记录"""
        try:
            with self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                sql = """
                SELECT id, user_question, expect_sql, actual_sql, 
                       evaluation_status, created_at, updated_at
                FROM text2sql_evaluation_records 
                WHERE expect_sql IS NOT NULL 
                  AND actual_sql IS NOT NULL
                  AND expect_sql != ''
                  AND actual_sql != ''
                ORDER BY id
                """
                cursor.execute(sql)
                records = cursor.fetchall()
                
                # 转换为字典列表
                result = []
                for record in records:
                    result.append({
                        'record_id': record['id'],
                        'question': record['user_question'],
                        'expect_sql': record['expect_sql'],
                        'actual_sql': record['actual_sql'],
                        'evaluation_status': record['evaluation_status'],
                        'created_at': record['created_at'].isoformat() if record['created_at'] else None,
                        'updated_at': record['updated_at'].isoformat() if record['updated_at'] else None
                    })
                
                print(f"查询到 {len(result)} 条有效评估记录")
                return result
                
        except Exception as e:
            print(f"查询评估记录失败: {e}")
            return []
    
    def calculate_sql_complexity(self, sql: str) -> float:
        """计算SQL复杂度分数"""
        if not sql:
            return 0.0
        
        sql_upper = sql.upper()
        complexity_score = 0.0
        
        # 基础分数
        complexity_score += 1.0
        
        # 关键字复杂度
        keywords = {
            'SELECT': 0.5, 'FROM': 0.5, 'WHERE': 1.0, 'GROUP BY': 2.0,
            'HAVING': 2.0, 'ORDER BY': 1.0, 'JOIN': 2.0, 'INNER JOIN': 2.0,
            'LEFT JOIN': 2.5, 'RIGHT JOIN': 2.5, 'FULL JOIN': 3.0,
            'UNION': 2.0, 'SUBQUERY': 3.0, 'EXISTS': 2.5, 'IN': 1.5,
            'CASE': 2.0, 'WHEN': 1.0, 'WITH': 3.0
        }
        
        for keyword, score in keywords.items():
            if keyword in sql_upper:
                complexity_score += score
        
        # 子查询复杂度
        subquery_count = sql_upper.count('(SELECT')
        complexity_score += subquery_count * 2.0
        
        # 函数复杂度
        functions = ['COUNT', 'SUM', 'AVG', 'MAX', 'MIN', 'DISTINCT']
        for func in functions:
            if func in sql_upper:
                complexity_score += 0.5
        
        return min(complexity_score, 10.0)  # 限制最大复杂度为10
    
    def simulate_evaluation_results(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """模拟评估结果（基于简单的规则）"""
        detailed_results = []
        
        for record in records:
            expect_sql = record['expect_sql'].strip()
            actual_sql = record['actual_sql'].strip()
            
            # 简单的相似度计算
            exact_match = expect_sql.lower() == actual_sql.lower()
            
            # 结构相似度（基于关键字匹配）
            expect_keywords = set(expect_sql.upper().split())
            actual_keywords = set(actual_sql.upper().split())
            
            if len(expect_keywords) > 0:
                structure_similarity = len(expect_keywords & actual_keywords) / len(expect_keywords | actual_keywords)
            else:
                structure_similarity = 0.0
            
            # 内容相似度（基于字符相似度）
            if len(expect_sql) > 0:
                common_chars = sum(1 for a, b in zip(expect_sql.lower(), actual_sql.lower()) if a == b)
                content_similarity = common_chars / max(len(expect_sql), len(actual_sql))
            else:
                content_similarity = 0.0
            
            # 结果集相似度（结构和内容的加权平均）
            result_set_similarity = (structure_similarity * 0.6 + content_similarity * 0.4)
            
            # SQL复杂度
            sql_complexity = self.calculate_sql_complexity(expect_sql)
            
            # 相似度等级
            if result_set_similarity >= 0.8:
                similarity_level = "高"
            elif result_set_similarity >= 0.5:
                similarity_level = "中"
            else:
                similarity_level = "低"
            
            detailed_result = {
                'record_id': record['record_id'],
                'question': record['question'],
                'expect_sql': expect_sql,
                'actual_sql': actual_sql,
                'exact_match': exact_match,
                'result_set_similarity': round(result_set_similarity, 4),
                'structure_similarity': round(structure_similarity, 4),
                'content_similarity': round(content_similarity, 4),
                'sql_complexity_score': round(sql_complexity, 2),
                'similarity_level': similarity_level
            }
            
            detailed_results.append(detailed_result)
        
        # 计算汇总统计
        total_records = len(detailed_results)
        exact_match_count = sum(1 for r in detailed_results if r['exact_match'])
        
        # 相似度分布统计
        high_similarity_count = sum(1 for r in detailed_results if r['similarity_level'] == '高')
        medium_similarity_count = sum(1 for r in detailed_results if r['similarity_level'] == '中')
        low_similarity_count = sum(1 for r in detailed_results if r['similarity_level'] == '低')
        
        # 平均值计算
        avg_result_set_similarity = sum(r['result_set_similarity'] for r in detailed_results) / total_records if total_records > 0 else 0
        avg_structure_similarity = sum(r['structure_similarity'] for r in detailed_results) / total_records if total_records > 0 else 0
        avg_content_similarity = sum(r['content_similarity'] for r in detailed_results) / total_records if total_records > 0 else 0
        avg_sql_complexity = sum(r['sql_complexity_score'] for r in detailed_results) / total_records if total_records > 0 else 0
        
        evaluation_summary = {
            'total_records': total_records,
            'exact_match_count': exact_match_count,
            'exact_match_rate': exact_match_count / total_records if total_records > 0 else 0,
            'average_result_set_similarity': round(avg_result_set_similarity, 4),
            'average_structure_similarity': round(avg_structure_similarity, 4),
            'average_content_similarity': round(avg_content_similarity, 4),
            'average_sql_complexity': round(avg_sql_complexity, 2),
            'similarity_distribution': {
                'high_similarity_count': high_similarity_count,
                'high_similarity_rate': high_similarity_count / total_records if total_records > 0 else 0,
                'medium_similarity_count': medium_similarity_count,
                'medium_similarity_rate': medium_similarity_count / total_records if total_records > 0 else 0,
                'low_similarity_count': low_similarity_count,
                'low_similarity_rate': low_similarity_count / total_records if total_records > 0 else 0
            },
            'evaluation_timestamp': datetime.now().isoformat()
        }
        
        return {
            'evaluation_summary': evaluation_summary,
            'detailed_results': detailed_results
        }
    
    def generate_report_data(self, output_file: str = "evaluation_report_data.json") -> str:
        """生成报告数据"""
        print("开始查询评估数据...")
        
        # 查询数据库记录
        records = self.query_evaluation_records()
        
        if not records:
            print("没有找到有效的评估记录")
            return None
        
        print("开始生成评估结果...")
        
        # 生成评估结果
        evaluation_results = self.simulate_evaluation_results(records)
        
        # 保存到文件
        output_path = os.path.join(os.path.dirname(__file__), output_file)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(evaluation_results, f, ensure_ascii=False, indent=2)
        
        print(f"评估报告数据已生成: {output_path}")
        
        # 打印摘要
        summary = evaluation_results['evaluation_summary']
        print("\n评估摘要:")
        print(f"  总记录数: {summary['total_records']}")
        print(f"  精确匹配率: {summary['exact_match_rate']:.2%}")
        print(f"  平均结果集相似度: {summary['average_result_set_similarity']:.4f}")
        print(f"  高相似度记录: {summary['similarity_distribution']['high_similarity_count']} ({summary['similarity_distribution']['high_similarity_rate']:.1%})")
        print(f"  中等相似度记录: {summary['similarity_distribution']['medium_similarity_count']} ({summary['similarity_distribution']['medium_similarity_rate']:.1%})")
        print(f"  低相似度记录: {summary['similarity_distribution']['low_similarity_count']} ({summary['similarity_distribution']['low_similarity_rate']:.1%})")
        
        return output_path
    
    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            print("数据库连接已关闭")


def main():
    """主函数"""
    query_tool = EvaluationDataQuery()
    
    try:
        # 生成报告数据
        output_file = query_tool.generate_report_data()
        
        if output_file:
            print(f"\n✅ 评估报告数据生成成功: {output_file}")
            print("可以使用此文件生成HTML报告")
        else:
            print("❌ 评估报告数据生成失败")
    
    except Exception as e:
        print(f"❌ 生成过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        query_tool.close()


if __name__ == "__main__":
    main()