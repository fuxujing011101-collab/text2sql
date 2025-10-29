#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Text2SQL综合评估器
整合多种评估方法，提供完整的NL2SQL评估解决方案
"""

import os
import json
import pandas as pd
from datetime import datetime
from typing import Dict, List, Any, Optional
import logging

from ..core.evaluation_framework import NL2SQLEvaluationFramework
from .exact_match_evaluator import ExactMatchEvaluator
from .execution_accuracy_evaluator import ExecutionAccuracyEvaluator

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class Text2SQLEvaluator:
    """Text2SQL综合评估器"""
    
    def __init__(self, db_config: Dict = None, enable_execution: bool = True):
        """
        初始化评估器
        
        Args:
            db_config: 数据库配置（用于执行准确性评估）
            enable_execution: 是否启用执行准确性评估
        """
        self.framework = NL2SQLEvaluationFramework()
        self.enable_execution = enable_execution
        
        # 添加精确匹配评估器
        self.exact_match_evaluator = ExactMatchEvaluator()
        self.framework.add_evaluator(self.exact_match_evaluator)
        
        # 添加执行准确性评估器（如果启用）
        if enable_execution and db_config:
            try:
                self.execution_evaluator = ExecutionAccuracyEvaluator(db_config)
                self.framework.add_evaluator(self.execution_evaluator)
                logger.info("已启用执行准确性评估")
            except Exception as e:
                logger.warning(f"执行准确性评估器初始化失败: {e}")
                self.enable_execution = False
        else:
            self.enable_execution = False
            logger.info("未启用执行准确性评估")
    
    def load_test_data(self, csv_file_path: str = None) -> pd.DataFrame:
        """
        加载测试数据
        
        Args:
            csv_file_path: CSV文件路径
            
        Returns:
            测试数据DataFrame
        """
        file_path = csv_file_path or self.eval_config['csv_file_path']
        
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"测试数据文件不存在: {file_path}")
        
        try:
            # 尝试多种编码方式
            encodings = ['utf-8', 'gbk', 'gb2312', 'utf-8-sig']
            df = None
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                raise Exception("无法使用常见编码读取CSV文件")
            
            # 验证必要的列是否存在
            required_columns = ['user_question', 'expect_sql', 'actual_sql']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                raise ValueError(f"CSV文件缺少必要的列: {missing_columns}")
            
            # 清理数据
            df = df.dropna(subset=['expect_sql', 'actual_sql'])
            
            return df
            
        except Exception as e:
            raise Exception(f"加载测试数据失败: {e}")
    
    def evaluate_single(self, predicted_sql: str, expected_sql: str, question: str = "") -> Dict:
        """
        单个样本评估
        
        Args:
            predicted_sql: 预测的SQL
            expected_sql: 期望的SQL
            question: 用户问题
            
        Returns:
            评估结果字典
        """
        result = {
            'question': question,
            'predicted_sql': predicted_sql,
            'expected_sql': expected_sql,
            'timestamp': datetime.now().isoformat()
        }
        
        # 精确匹配评估
        try:
            em_result = self.em_evaluator.exact_match(predicted_sql, expected_sql)
            result['exact_match'] = em_result
            
            if not em_result:
                # 获取不匹配的详细信息
                mismatch_details = self.em_evaluator.get_mismatch_details(predicted_sql, expected_sql)
                result['mismatch_details'] = mismatch_details
            
        except Exception as e:
            result['exact_match'] = False
            result['em_error'] = str(e)
        
        # 执行准确性评估
        try:
            ex_result = self.ex_evaluator.execution_accuracy(predicted_sql, expected_sql)
            result['execution_accuracy'] = ex_result
            
        except Exception as e:
            result['execution_accuracy'] = {
                'execution_match': False,
                'error': str(e)
            }
        
        return result
    
    def evaluate_batch(self, csv_file_path: str = None) -> Dict:
        """
        批量评估
        
        Args:
            csv_file_path: CSV文件路径
            
        Returns:
            评估结果字典
        """
        # 加载测试数据
        df = self.load_test_data(csv_file_path)
        
        print(f"加载了 {len(df)} 条测试数据")
        
        # 提取数据
        questions = df['user_question'].tolist()
        predictions = df['actual_sql'].tolist()
        expectations = df['expect_sql'].tolist()
        
        # 精确匹配评估
        print("开始精确匹配(EM)评估...")
        em_results = self.em_evaluator.evaluate_batch(predictions, expectations)
        
        # 执行准确性评估
        print("开始执行准确性(EX)评估...")
        ex_results = self.ex_evaluator.evaluate_batch(predictions, expectations)
        
        # 合并结果
        detailed_results = []
        for i in range(len(df)):
            item_result = {
                'index': i,
                'question': questions[i],
                'predicted_sql': predictions[i],
                'expected_sql': expectations[i],
                'exact_match': em_results['results'][i]['exact_match'],
                'execution_match': ex_results['results'][i]['execution_match'],
                'em_details': em_results['results'][i],
                'ex_details': ex_results['results'][i]
            }
            detailed_results.append(item_result)
        
        # 计算综合统计
        total_count = len(df)
        em_correct = em_results['correct_count']
        ex_correct = ex_results['correct_count']
        
        # 计算同时满足EM和EX的数量
        both_correct = sum(1 for r in detailed_results if r['exact_match'] and r['execution_match'])
        
        summary = {
            'total_count': total_count,
            'exact_match': {
                'correct_count': em_correct,
                'accuracy': em_results['accuracy']
            },
            'execution_accuracy': {
                'correct_count': ex_correct,
                'accuracy': ex_results['accuracy']
            },
            'both_correct': {
                'correct_count': both_correct,
                'accuracy': both_correct / total_count if total_count > 0 else 0.0
            },
            'evaluation_timestamp': datetime.now().isoformat()
        }
        
        return {
            'summary': summary,
            'detailed_results': detailed_results,
            'em_results': em_results,
            'ex_results': ex_results
        }
    
    def generate_report(self, evaluation_results: Dict, output_dir: str = ".") -> Dict:
        """
        生成评估报告
        
        Args:
            evaluation_results: 评估结果
            output_dir: 输出目录
            
        Returns:
            报告文件路径字典
        """
        report_files = {}
        
        # 生成JSON报告
        if self.output_config.get('enable_file_output', True):
            json_report_path = os.path.join(output_dir, self.output_config['report_file'])
            with open(json_report_path, 'w', encoding='utf-8') as f:
                json.dump(evaluation_results, f, ensure_ascii=False, indent=2, default=str)
            report_files['json_report'] = json_report_path
            
            # 生成详细文本报告
            text_report_path = os.path.join(output_dir, self.output_config['detailed_report_file'])
            self._generate_text_report(evaluation_results, text_report_path)
            report_files['text_report'] = text_report_path
        
        # 控制台输出
        if self.output_config.get('enable_console_output', True):
            self._print_summary(evaluation_results['summary'])
        
        return report_files
    
    def _generate_text_report(self, results: Dict, output_path: str):
        """生成详细的文本报告"""
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("Text2SQL 评估详细报告\n")
            f.write("=" * 80 + "\n\n")
            
            # 摘要信息
            summary = results['summary']
            f.write("评估摘要:\n")
            f.write("-" * 40 + "\n")
            f.write(f"总样本数: {summary['total_count']}\n")
            f.write(f"精确匹配(EM) 准确率: {summary['exact_match']['accuracy']:.4f} ({summary['exact_match']['correct_count']}/{summary['total_count']})\n")
            f.write(f"执行准确性(EX) 准确率: {summary['execution_accuracy']['accuracy']:.4f} ({summary['execution_accuracy']['correct_count']}/{summary['total_count']})\n")
            f.write(f"双重正确 准确率: {summary['both_correct']['accuracy']:.4f} ({summary['both_correct']['correct_count']}/{summary['total_count']})\n")
            f.write(f"评估时间: {summary['evaluation_timestamp']}\n\n")
            
            # 详细结果
            f.write("详细结果:\n")
            f.write("-" * 40 + "\n")
            
            for i, result in enumerate(results['detailed_results']):
                f.write(f"\n样本 {i+1}:\n")
                f.write(f"问题: {result['question']}\n")
                f.write(f"期望SQL: {result['expected_sql']}\n")
                f.write(f"预测SQL: {result['predicted_sql']}\n")
                f.write(f"精确匹配: {'✓' if result['exact_match'] else '✗'}\n")
                f.write(f"执行准确性: {'✓' if result['execution_match'] else '✗'}\n")
                
                # 如果有错误，显示错误信息
                if not result['exact_match'] and 'mismatch_details' in result['em_details']:
                    details = result['em_details']['mismatch_details']
                    if details.get('only_in_predicted'):
                        f.write(f"仅在预测中: {details['only_in_predicted']}\n")
                    if details.get('only_in_expected'):
                        f.write(f"仅在期望中: {details['only_in_expected']}\n")
                
                if not result['execution_match']:
                    ex_details = result['ex_details']
                    if ex_details.get('expected_error'):
                        f.write(f"期望SQL错误: {ex_details['expected_error']}\n")
                    if ex_details.get('predicted_error'):
                        f.write(f"预测SQL错误: {ex_details['predicted_error']}\n")
                
                f.write("-" * 40 + "\n")
    
    def _print_summary(self, summary: Dict):
        """打印摘要信息到控制台"""
        print("\n" + "=" * 60)
        print("Text2SQL 评估结果摘要")
        print("=" * 60)
        print(f"总样本数: {summary['total_count']}")
        print(f"精确匹配(EM) 准确率: {summary['exact_match']['accuracy']:.4f} ({summary['exact_match']['correct_count']}/{summary['total_count']})")
        print(f"执行准确性(EX) 准确率: {summary['execution_accuracy']['accuracy']:.4f} ({summary['execution_accuracy']['correct_count']}/{summary['total_count']})")
        print(f"双重正确 准确率: {summary['both_correct']['accuracy']:.4f} ({summary['both_correct']['correct_count']}/{summary['total_count']})")
        print("=" * 60)


def main():
    """主函数"""
    try:
        # 创建评估器
        evaluator = Text2SQLEvaluator()
        
        # 执行批量评估
        print("开始Text2SQL评估...")
        results = evaluator.evaluate_batch("example/test.csv")
        
        # 生成报告
        print("生成评估报告...")
        report_files = evaluator.generate_report(results)
        
        print(f"\n评估完成！")
        if report_files:
            print("报告文件:")
            for report_type, file_path in report_files.items():
                print(f"  {report_type}: {file_path}")
        
    except Exception as e:
        print(f"评估过程中发生错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()