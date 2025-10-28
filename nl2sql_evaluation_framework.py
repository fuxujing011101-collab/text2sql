#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NL2SQL评估框架
用于评估自然语言转SQL的质量和准确性
"""

import pandas as pd
import json
import re
from typing import Dict, List, Tuple, Any
from abc import ABC, abstractmethod
from datetime import datetime
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class BaseEvaluator(ABC):
    """评估器基类"""
    
    def __init__(self, name: str):
        self.name = name
    
    @abstractmethod
    def evaluate(self, expected_sql: str, actual_sql: str, question: str = None) -> Dict[str, Any]:
        """
        评估方法
        
        Args:
            expected_sql: 期望的SQL语句
            actual_sql: 实际生成的SQL语句
            question: 自然语言问题（可选）
            
        Returns:
            评估结果字典
        """
        pass


class NL2SQLEvaluationFramework:
    """NL2SQL评估框架主类"""
    
    def __init__(self):
        self.evaluators = []
        self.results = []
        
    def add_evaluator(self, evaluator: BaseEvaluator):
        """添加评估器"""
        self.evaluators.append(evaluator)
        logger.info(f"已添加评估器: {evaluator.name}")
    
    def load_data_from_csv(self, csv_path: str) -> List[Dict[str, str]]:
        """
        从CSV文件加载评估数据
        
        Args:
            csv_path: CSV文件路径
            
        Returns:
            评估数据列表
        """
        try:
            df = pd.read_csv(csv_path, encoding='utf-8')
            logger.info(f"成功加载CSV文件: {csv_path}, 共{len(df)}条记录")
            
            # 验证必要的列是否存在
            required_columns = ['user_question', 'expect_sql', 'actual_sql']
            missing_columns = [col for col in required_columns if col not in df.columns]
            if missing_columns:
                raise ValueError(f"CSV文件缺少必要的列: {missing_columns}")
            
            # 转换为字典列表
            data = []
            for _, row in df.iterrows():
                data.append({
                    'question': str(row['user_question']).strip(),
                    'expected_sql': str(row['expect_sql']).strip(),
                    'actual_sql': str(row['actual_sql']).strip()
                })
            
            return data
            
        except Exception as e:
            logger.error(f"加载CSV文件失败: {e}")
            raise
    
    def evaluate_dataset(self, data: List[Dict[str, str]]) -> Dict[str, Any]:
        """
        评估整个数据集
        
        Args:
            data: 评估数据列表
            
        Returns:
            综合评估结果
        """
        if not self.evaluators:
            raise ValueError("请先添加至少一个评估器")
        
        logger.info(f"开始评估数据集，共{len(data)}条记录，{len(self.evaluators)}个评估器")
        
        # 存储所有评估结果
        all_results = []
        
        # 对每条数据进行评估
        for i, item in enumerate(data):
            logger.info(f"评估第{i+1}/{len(data)}条记录")
            
            item_results = {
                'index': i,
                'question': item['question'],
                'expected_sql': item['expected_sql'],
                'actual_sql': item['actual_sql'],
                'evaluations': {}
            }
            
            # 使用所有评估器进行评估
            for evaluator in self.evaluators:
                try:
                    result = evaluator.evaluate(
                        item['expected_sql'], 
                        item['actual_sql'], 
                        item['question']
                    )
                    item_results['evaluations'][evaluator.name] = result
                except Exception as e:
                    logger.error(f"评估器{evaluator.name}评估失败: {e}")
                    item_results['evaluations'][evaluator.name] = {
                        'error': str(e),
                        'score': 0.0
                    }
            
            all_results.append(item_results)
        
        # 计算综合统计
        summary = self._calculate_summary(all_results)
        
        return {
            'summary': summary,
            'detailed_results': all_results,
            'evaluation_time': datetime.now().isoformat()
        }
    
    def _calculate_summary(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """计算评估摘要统计"""
        summary = {
            'total_samples': len(results),
            'evaluator_stats': {}
        }
        
        # 为每个评估器计算统计信息
        for evaluator in self.evaluators:
            evaluator_name = evaluator.name
            scores = []
            success_count = 0
            
            for result in results:
                eval_result = result['evaluations'].get(evaluator_name, {})
                if 'error' not in eval_result:
                    scores.append(eval_result.get('score', 0.0))
                    success_count += 1
            
            if scores:
                summary['evaluator_stats'][evaluator_name] = {
                    'average_score': sum(scores) / len(scores),
                    'max_score': max(scores),
                    'min_score': min(scores),
                    'success_rate': success_count / len(results),
                    'total_evaluations': len(results),
                    'successful_evaluations': success_count
                }
            else:
                summary['evaluator_stats'][evaluator_name] = {
                    'average_score': 0.0,
                    'max_score': 0.0,
                    'min_score': 0.0,
                    'success_rate': 0.0,
                    'total_evaluations': len(results),
                    'successful_evaluations': 0
                }
        
        return summary
    
    def save_results(self, results: Dict[str, Any], output_path: str):
        """保存评估结果到JSON文件"""
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            logger.info(f"评估结果已保存到: {output_path}")
        except Exception as e:
            logger.error(f"保存结果失败: {e}")
            raise
    
    def generate_report(self, results: Dict[str, Any], report_path: str):
        """生成详细的评估报告"""
        try:
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write("# NL2SQL评估报告\n\n")
                f.write(f"评估时间: {results['evaluation_time']}\n")
                f.write(f"总样本数: {results['summary']['total_samples']}\n\n")
                
                # 评估器统计
                f.write("## 评估器统计\n\n")
                for evaluator_name, stats in results['summary']['evaluator_stats'].items():
                    f.write(f"### {evaluator_name}\n")
                    f.write(f"- 平均分数: {stats['average_score']:.4f}\n")
                    f.write(f"- 最高分数: {stats['max_score']:.4f}\n")
                    f.write(f"- 最低分数: {stats['min_score']:.4f}\n")
                    f.write(f"- 成功率: {stats['success_rate']:.2%}\n")
                    f.write(f"- 成功评估数: {stats['successful_evaluations']}/{stats['total_evaluations']}\n\n")
                
                # 详细结果
                f.write("## 详细评估结果\n\n")
                for i, result in enumerate(results['detailed_results']):
                    f.write(f"### 样本 {i+1}\n")
                    f.write(f"**问题**: {result['question']}\n\n")
                    f.write(f"**期望SQL**: \n```sql\n{result['expected_sql']}\n```\n\n")
                    f.write(f"**实际SQL**: \n```sql\n{result['actual_sql']}\n```\n\n")
                    
                    f.write("**评估结果**:\n")
                    for eval_name, eval_result in result['evaluations'].items():
                        if 'error' in eval_result:
                            f.write(f"- {eval_name}: 错误 - {eval_result['error']}\n")
                        else:
                            f.write(f"- {eval_name}: {eval_result.get('score', 0.0):.4f}")
                            if 'details' in eval_result:
                                f.write(f" ({eval_result['details']})")
                            f.write("\n")
                    f.write("\n")
            
            logger.info(f"评估报告已生成: {report_path}")
            
        except Exception as e:
            logger.error(f"生成报告失败: {e}")
            raise


def normalize_sql(sql: str) -> str:
    """
    标准化SQL语句，用于比较
    
    Args:
        sql: 原始SQL语句
        
    Returns:
        标准化后的SQL语句
    """
    if not sql:
        return ""
    
    # 移除多余的空白字符
    sql = re.sub(r'\s+', ' ', sql.strip())
    
    # 转换为大写（关键字）
    sql = sql.upper()
    
    # 移除末尾的分号
    sql = sql.rstrip(';')
    
    return sql


if __name__ == "__main__":
    # 示例用法
    framework = NL2SQLEvaluationFramework()
    
    # 这里会在后续添加具体的评估器
    print("NL2SQL评估框架已初始化")
    print("请使用add_evaluator()方法添加评估器")