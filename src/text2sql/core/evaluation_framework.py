#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NL2SQL评估框架
用于评估自然语言转SQL的质量和准确性
"""

import pandas as pd
import json
import re
import uuid
from typing import Dict, List, Tuple, Any, Optional
from abc import ABC, abstractmethod
from datetime import datetime
import logging

# 导入数据库管理器
from .database_manager import DatabaseManager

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
    
    def __init__(self, evaluators: Dict[str, Any] = None, db_manager: DatabaseManager = None):
        """
        初始化评估框架
        
        Args:
            evaluators: 评估器字典
            db_manager: 数据库管理器实例
        """
        self.evaluators = evaluators or []
        self.results = []
        self.db_manager = db_manager or DatabaseManager()
        
    def add_evaluator(self, evaluator: BaseEvaluator):
        """添加评估器"""
        self.evaluators.append(evaluator)
        logger.info(f"已添加评估器: {evaluator.name}")
    
    def load_data_from_database(self, limit: int = None, status_filter: str = None) -> List[Dict[str, Any]]:
        """
        从数据库加载评估记录
        
        Args:
            limit: 限制返回记录数
            status_filter: 状态过滤条件
            
        Returns:
            List[Dict]: 评估记录列表
        """
        if not self.db_manager:
            logger.error("数据库管理器未配置")
            return []
        
        try:
            if not self.db_manager.connect():
                return []
            
            # 使用fetch_records方法获取数据
            records = self.db_manager.fetch_records(
                table_name='text2sql_evaluation_records',
                limit=limit,
                status_filter=status_filter
            )
            
            # 转换为标准格式
            formatted_data = []
            for record in records:
                formatted_record = {
                    'id': record.get('id'),
                    'question': record.get('user_question', ''),
                    'expected_sql': record.get('expect_sql', ''),
                    'actual_sql': record.get('actual_sql', ''),
                    'generated_sql': record.get('generated_sql', '')
                }
                formatted_data.append(formatted_record)
            
            logger.info(f"从数据库加载了 {len(formatted_data)} 条记录")
            return formatted_data
            
        except Exception as e:
            logger.error(f"从数据库加载数据失败: {e}")
            return []
        finally:
            self.db_manager.disconnect()
    
    def query_evaluation_results(self, batch_id: Optional[str] = None, 
                               limit: int = 100, 
                               min_score: Optional[float] = None,
                               status: str = 'completed') -> List[Dict[str, Any]]:
        """查询评估结果"""
        try:
            if not self.db_manager.connect():
                return []
            
            conditions = ["evaluation_status = %s"]
            params = [status]
            
            if batch_id:
                conditions.append("evaluation_batch_id = %s")
                params.append(batch_id)
            
            if min_score is not None:
                conditions.append("overall_score >= %s")
                params.append(min_score)
            
            where_clause = " AND ".join(conditions)
            
            query = f"""
                SELECT 
                    evaluation_id, evaluation_batch_id, source_record_id,
                    user_question, expect_sql, actual_sql, generated_sql,
                    exact_match_score, execution_accuracy_score, 
                    result_similarity_score, overall_score,
                    exact_match_details, execution_details, similarity_details,
                    created_at
                FROM nl2sql_evaluation_results 
                WHERE {where_clause}
                ORDER BY overall_score DESC, created_at DESC
                LIMIT %s
            """
            
            params.append(limit)
            results = self.db_manager.fetch_all(query, params)
            
            # 转换结果格式
            formatted_results = []
            for row in results:
                result = {
                    'evaluation_id': row[0],
                    'batch_id': row[1],
                    'source_record_id': row[2],
                    'question': row[3],
                    'expected_sql': row[4],
                    'actual_sql': row[5],
                    'generated_sql': row[6],
                    'scores': {
                        'exact_match': row[7],
                        'execution_accuracy': row[8],
                        'result_similarity': row[9],
                        'overall': row[10]
                    },
                    'details': {
                        'exact_match': json.loads(row[11]) if row[11] else {},
                        'execution': json.loads(row[12]) if row[12] else {},
                        'similarity': json.loads(row[13]) if row[13] else {}
                    },
                    'created_at': row[14]
                }
                formatted_results.append(result)
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"查询评估结果失败: {e}")
            return []
        finally:
            self.db_manager.disconnect()
    
    def get_batch_summary(self, batch_id: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """获取批次汇总信息"""
        try:
            if not self.db_manager.connect():
                return []
            
            if batch_id:
                query = """
                    SELECT batch_id, batch_name, total_samples, completed_samples, failed_samples,
                           avg_exact_match_score, avg_execution_accuracy_score, 
                           avg_result_similarity_score, avg_overall_score,
                           max_exact_match_score, max_execution_accuracy_score,
                           max_result_similarity_score, max_overall_score,
                           status, created_at, completed_at
                    FROM nl2sql_evaluation_batch_summary 
                    WHERE batch_id = %s
                """
                params = [batch_id]
            else:
                query = """
                    SELECT batch_id, batch_name, total_samples, completed_samples, failed_samples,
                           avg_exact_match_score, avg_execution_accuracy_score, 
                           avg_result_similarity_score, avg_overall_score,
                           max_exact_match_score, max_execution_accuracy_score,
                           max_result_similarity_score, max_overall_score,
                           status, created_at, completed_at
                    FROM nl2sql_evaluation_batch_summary 
                    ORDER BY created_at DESC
                    LIMIT %s
                """
                params = [limit]
            
            results = self.db_manager.fetch_all(query, params)
            
            # 转换结果格式
            formatted_results = []
            for row in results:
                result = {
                    'batch_id': row[0],
                    'batch_name': row[1],
                    'total_samples': row[2],
                    'completed_samples': row[3],
                    'failed_samples': row[4],
                    'avg_scores': {
                        'exact_match': row[5],
                        'execution_accuracy': row[6],
                        'result_similarity': row[7],
                        'overall': row[8]
                    },
                    'max_scores': {
                        'exact_match': row[9],
                        'execution_accuracy': row[10],
                        'result_similarity': row[11],
                        'overall': row[12]
                    },
                    'status': row[13],
                    'created_at': row[14],
                    'completed_at': row[15]
                }
                formatted_results.append(result)
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"获取批次汇总失败: {e}")
            return []
        finally:
            self.db_manager.disconnect()
    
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
    
    def evaluate_dataset(self, data: List[Dict[str, Any]], batch_name: str = None, save_to_db: bool = True) -> Dict[str, Any]:
        """
        评估整个数据集
        
        Args:
            data: 评估数据列表
            batch_name: 批次名称
            save_to_db: 是否保存结果到数据库
            
        Returns:
            综合评估结果
        """
        if not self.evaluators:
            raise ValueError("请先添加至少一个评估器")
        
        logger.info(f"开始评估数据集，共{len(data)}条记录，{len(self.evaluators)}个评估器")
        
        # 生成批次ID
        batch_id = str(uuid.uuid4())[:8] + datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 如果需要保存到数据库，先创建批次记录
        if save_to_db:
            self._create_evaluation_batch(batch_id, batch_name, len(data))
        
        # 存储所有评估结果
        all_results = []
        completed_count = 0
        failed_count = 0
        
        # 对每条数据进行评估
        for i, item in enumerate(data):
            logger.info(f"评估第{i+1}/{len(data)}条记录")
            
            item_results = {
                'index': i,
                'id': item.get('id'),
                'question': item['question'],
                'expected_sql': item['expected_sql'],
                'actual_sql': item.get('actual_sql', ''),
                'generated_sql': item.get('generated_sql', ''),
                'evaluations': {}
            }
            
            evaluation_success = True
            
            # 使用所有评估器进行评估
            for evaluator in self.evaluators:
                try:
                    # 优先使用generated_sql，如果没有则使用actual_sql
                    sql_to_evaluate = item.get('generated_sql') or item.get('actual_sql', '')
                    
                    result = evaluator.evaluate(
                        item['expected_sql'], 
                        sql_to_evaluate, 
                        item['question']
                    )
                    item_results['evaluations'][evaluator.name] = result
                except Exception as e:
                    logger.error(f"评估器{evaluator.name}评估失败: {e}")
                    item_results['evaluations'][evaluator.name] = {
                        'error': str(e),
                        'score': 0.0
                    }
                    evaluation_success = False
            
            if evaluation_success:
                completed_count += 1
            else:
                failed_count += 1
            
            # 保存单条评估结果到数据库
            if save_to_db:
                self._save_evaluation_result(batch_id, item, item_results)
            
            all_results.append(item_results)
        
        # 计算综合统计
        summary = self._calculate_summary(all_results)
        
        # 更新批次汇总
        if save_to_db:
            self._update_batch_summary(batch_id, summary, completed_count, failed_count)
        
        return {
            'batch_id': batch_id,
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
    
    def _create_evaluation_batch(self, batch_id: str, batch_name: str, total_samples: int):
        """创建评估批次记录"""
        try:
            if not self.db_manager.connect():
                return
            
            query = """
                INSERT INTO nl2sql_evaluation_batch_summary 
                (batch_id, batch_name, total_samples, status, evaluator_version)
                VALUES (%s, %s, %s, %s, %s)
            """
            
            evaluator_version = "v1.0"  # 可以从配置中获取
            
            self.db_manager.execute_query(query, [
                batch_id, 
                batch_name or f"Batch_{batch_id}", 
                total_samples, 
                'running',
                evaluator_version
            ])
            
            logger.info(f"创建评估批次: {batch_id}")
            
        except Exception as e:
            logger.error(f"创建评估批次失败: {e}")
        finally:
            self.db_manager.disconnect()
    
    def _save_evaluation_result(self, batch_id: str, item: Dict[str, Any], item_results: Dict[str, Any]):
        """保存单条评估结果到数据库"""
        try:
            if not self.db_manager.connect():
                return
            
            # 提取评估分数
            exact_match_score = 0.0
            execution_accuracy_score = 0.0
            result_similarity_score = 0.0
            semantic_similarity_score = 0.0
            
            exact_match_details = {}
            execution_details = {}
            similarity_details = {}
            
            for eval_name, eval_result in item_results['evaluations'].items():
                if 'error' not in eval_result:
                    score = eval_result.get('score', 0.0)
                    if 'Exact Match' in eval_name:
                        exact_match_score = score
                        exact_match_details = eval_result
                    elif 'Execution' in eval_name:
                        execution_accuracy_score = score
                        execution_details = eval_result
                    elif 'Similarity' in eval_name:
                        result_similarity_score = score
                        similarity_details = eval_result
            
            # 计算综合分数（可以根据需要调整权重）
            overall_score = (exact_match_score * 0.4 + 
                           execution_accuracy_score * 0.4 + 
                           result_similarity_score * 0.2)
            
            query = """
                INSERT INTO nl2sql_evaluation_results 
                (evaluation_batch_id, source_record_id, user_question, expect_sql, 
                 actual_sql, generated_sql, exact_match_score, execution_accuracy_score,
                 result_similarity_score, semantic_similarity_score, exact_match_details,
                 execution_details, similarity_details, overall_score, evaluation_status,
                 evaluator_version)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            self.db_manager.execute_query(query, [
                batch_id,
                item.get('id'),
                item['question'],
                item['expected_sql'],
                item.get('actual_sql', ''),
                item.get('generated_sql', ''),
                exact_match_score,
                execution_accuracy_score,
                result_similarity_score,
                semantic_similarity_score,
                json.dumps(exact_match_details, ensure_ascii=False),
                json.dumps(execution_details, ensure_ascii=False),
                json.dumps(similarity_details, ensure_ascii=False),
                overall_score,
                'completed',
                'v1.0'
            ])
            
        except Exception as e:
            logger.error(f"保存评估结果失败: {e}")
        finally:
            self.db_manager.disconnect()
    
    def _update_batch_summary(self, batch_id: str, summary: Dict[str, Any], completed_count: int, failed_count: int):
        """更新批次汇总统计"""
        try:
            if not self.db_manager.connect():
                return
            
            # 计算平均分数
            evaluator_stats = summary.get('evaluator_stats', {})
            
            avg_exact_match = 0.0
            avg_execution = 0.0
            avg_similarity = 0.0
            max_exact_match = 0.0
            max_execution = 0.0
            max_similarity = 0.0
            
            for eval_name, stats in evaluator_stats.items():
                if 'Exact Match' in eval_name:
                    avg_exact_match = stats.get('average_score', 0.0)
                    max_exact_match = stats.get('max_score', 0.0)
                elif 'Execution' in eval_name:
                    avg_execution = stats.get('average_score', 0.0)
                    max_execution = stats.get('max_score', 0.0)
                elif 'Similarity' in eval_name:
                    avg_similarity = stats.get('average_score', 0.0)
                    max_similarity = stats.get('max_score', 0.0)
            
            avg_overall = (avg_exact_match * 0.4 + avg_execution * 0.4 + avg_similarity * 0.2)
            max_overall = max(max_exact_match, max_execution, max_similarity)
            
            query = """
                UPDATE nl2sql_evaluation_batch_summary 
                SET completed_samples = %s, failed_samples = %s,
                    avg_exact_match_score = %s, avg_execution_accuracy_score = %s,
                    avg_result_similarity_score = %s, avg_overall_score = %s,
                    max_exact_match_score = %s, max_execution_accuracy_score = %s,
                    max_result_similarity_score = %s, max_overall_score = %s,
                    status = %s, completed_at = CURRENT_TIMESTAMP
                WHERE batch_id = %s
            """
            
            self.db_manager.execute_query(query, [
                completed_count, failed_count,
                avg_exact_match, avg_execution, avg_similarity, avg_overall,
                max_exact_match, max_execution, max_similarity, max_overall,
                'completed',
                batch_id
            ])
            
            logger.info(f"更新批次汇总: {batch_id}")
            
        except Exception as e:
            logger.error(f"更新批次汇总失败: {e}")
        finally:
            self.db_manager.disconnect()
    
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