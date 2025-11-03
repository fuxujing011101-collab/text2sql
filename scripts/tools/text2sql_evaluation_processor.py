#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Text2SQL评估处理器
功能：
1. 从数据库查询user_question和expect_sql数据
2. 调用Text2SQL API生成actual_sql
3. 使用三个评估器进行评估
4. 将评估结果存入数据库
"""
import re
import sys
import os
import json
import time
import logging
import requests
import psycopg2
import psycopg2.extras
import numpy as np
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass

# 添加项目根目录到Python路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, project_root)

# 导入配置
from config.database_config import DATABASE_CONFIG

# 导入评估器
from src.text2sql.evaluators.exact_match_evaluator import ExactMatchEvaluator
from src.text2sql.evaluators.execution_accuracy_evaluator import ExecutionAccuracyEvaluator
from src.text2sql.evaluators.result_set_similarity_adapter import ResultSetSimilarityAdapter

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('text2sql_evaluation.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def convert_numpy_types(obj):
    """
    将NumPy数据类型转换为Python原生数据类型
    
    Args:
        obj: 可能包含NumPy类型的对象
        
    Returns:
        转换后的Python原生类型对象
    """
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    else:
        return obj

# API配置
TEXT2SQL_API_CONFIG = {
    'url': 'http://10.32.155.115:8002/api/text2sql_2/generate',
    'headers': {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer fixed_access_token_123456'
    },
    'timeout': 30
}

@dataclass
class EvaluationRecord:
    """评估记录数据类"""
    record_id: int
    user_question: str
    expect_sql: str
    actual_sql: str = ""
    generated_sql: str = ""
    api_response: Dict = None
    evaluation_results: Dict = None
    processing_time_ms: int = 0
    error_message: str = ""


class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.connection = None
    
    def connect(self) -> bool:
        """连接数据库"""
        try:
            self.connection = psycopg2.connect(
                host=self.config['host'],
                port=self.config['port'],
                user=self.config['user'],
                password=self.config['password'],
                database=self.config['database']
            )
            logger.info(f"成功连接到数据库: {self.config['host']}:{self.config['port']}/{self.config['database']}")
            return True
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            return False
    
    def disconnect(self):
        """断开数据库连接"""
        if self.connection:
            self.connection.close()
            self.connection = None
            logger.info("数据库连接已断开")
    
    def query_evaluation_records(self, limit: int = 100) -> List[Dict[str, Any]]:
        """查询评估记录"""
        if not self.connection:
            logger.error("数据库未连接")
            return []
        
        try:
            with self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                sql = """
                SELECT id, user_question, expect_sql, actual_sql
                FROM text2sql_evaluation_records 
                WHERE user_question IS NOT NULL 
                  AND expect_sql IS NOT NULL
                  AND user_question != ''
                  AND expect_sql != ''
                ORDER BY id
                LIMIT %s
                """
                cursor.execute(sql, (limit,))
                records = cursor.fetchall()
                
                result = []
                for record in records:
                    result.append({
                        'record_id': record['id'],
                        'user_question': record['user_question'],
                        'expect_sql': record['expect_sql'],
                        'actual_sql': record.get('actual_sql', '') or ''
                    })
                
                logger.info(f"查询到 {len(result)} 条评估记录")
                return result
                
        except Exception as e:
            logger.error(f"查询评估记录失败: {e}")
            return []
    
    def query_record_by_id(self, record_id: int) -> Optional[Dict[str, Any]]:
        """Fetch a single evaluation record by id."""
        if not self.connection:
            logger.error("数据库未连接")
            return None

        try:
            with self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                sql = """
                SELECT id, user_question, expect_sql, actual_sql
                FROM text2sql_evaluation_records
                WHERE id = %s
                LIMIT 1
                """
                cursor.execute(sql, (record_id,))
                record = cursor.fetchone()
                if not record:
                    logger.warning("未找到指定ID的评估记录: %s", record_id)
                    return None

                return {
                    'record_id': record['id'],
                    'user_question': record['user_question'],
                    'expect_sql': record['expect_sql'],
                    'actual_sql': record.get('actual_sql', '') or ''
                }
        except Exception as e:
            logger.error("按ID查询评估记录失败: %s", e)
            return None

    def insert_evaluation_result(self, batch_id: str, record: EvaluationRecord) -> bool:
        """插入评估结果"""
        if not self.connection:
            logger.error("数据库未连接")
            return False
        
        try:
            with self.connection.cursor() as cursor:
                # 插入到nl2sql_evaluation_results表
                insert_sql = """
                INSERT INTO nl2sql_evaluation_results 
                (evaluation_batch_id, source_record_id, user_question, expect_sql, 
                 actual_sql, generated_sql, exact_match_score, execution_accuracy_score, 
                 result_similarity_score, overall_score, exact_match_details, 
                 execution_details, similarity_details, processing_time_ms, 
                 created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                now = datetime.now()
                eval_results = record.evaluation_results or {}
                
                # 计算综合分数
                exact_match_score = eval_results.get('exact_match', {}).get('score', 0.0)
                execution_score = eval_results.get('execution_accuracy', {}).get('score', 0.0)
                similarity_score = eval_results.get('result_similarity', {}).get('score', 0.0)
                overall_score = exact_match_score * 0.1 + execution_score * 0.1 + similarity_score * 0.8
                
                # 转换NumPy类型为Python原生类型
                exact_match_score = convert_numpy_types(exact_match_score)
                execution_score = convert_numpy_types(execution_score)
                similarity_score = convert_numpy_types(similarity_score)
                overall_score = convert_numpy_types(overall_score)
                
                values = (
                    batch_id,
                    record.record_id,
                    record.user_question,
                    record.expect_sql,
                    record.actual_sql,
                    record.generated_sql,
                    exact_match_score,
                    execution_score,
                    similarity_score,
                    overall_score,
                    json.dumps(convert_numpy_types(eval_results.get('exact_match', {})), ensure_ascii=False),
                    json.dumps(convert_numpy_types(eval_results.get('execution_accuracy', {})), ensure_ascii=False),
                    json.dumps(convert_numpy_types(eval_results.get('result_similarity', {})), ensure_ascii=False),
                    record.processing_time_ms,
                    now,
                    now
                )
                
                cursor.execute(insert_sql, values)
                self.connection.commit()
                return True
                
        except Exception as e:
            logger.error(f"插入评估结果失败: {e}")
            self.connection.rollback()
            return False
    
    def update_batch_summary(self, batch_id: str, batch_name: str, records: List[EvaluationRecord]):
        """更新批次汇总"""
        if not self.connection:
            return
        
        try:
            with self.connection.cursor() as cursor:
                # 计算统计信息
                total_samples = len(records)
                completed_samples = len([r for r in records if r.evaluation_results])
                failed_samples = total_samples - completed_samples
                
                # 计算平均分数
                valid_results = [r for r in records if r.evaluation_results]
                if valid_results:
                    avg_exact_match = sum(r.evaluation_results.get('exact_match', {}).get('score', 0.0) for r in valid_results) / len(valid_results)
                    avg_execution = sum(r.evaluation_results.get('execution_accuracy', {}).get('score', 0.0) for r in valid_results) / len(valid_results)
                    avg_similarity = sum(r.evaluation_results.get('result_similarity', {}).get('score', 0.0) for r in valid_results) / len(valid_results)
                    avg_overall = (avg_exact_match + avg_execution + avg_similarity) / 3.0
                    
                    # 转换NumPy类型为Python原生类型
                    avg_exact_match = convert_numpy_types(avg_exact_match)
                    avg_execution = convert_numpy_types(avg_execution)
                    avg_similarity = convert_numpy_types(avg_similarity)
                    avg_overall = convert_numpy_types(avg_overall)
                else:
                    avg_exact_match = avg_execution = avg_similarity = avg_overall = 0.0
                
                # 插入或更新批次汇总
                upsert_sql = """
                INSERT INTO nl2sql_evaluation_batch_summary 
                (batch_id, batch_name, total_samples, completed_samples, failed_samples,
                 avg_exact_match_score, avg_execution_accuracy_score, avg_result_similarity_score,
                 avg_overall_score, status, completed_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (batch_id) DO UPDATE SET
                    total_samples = EXCLUDED.total_samples,
                    completed_samples = EXCLUDED.completed_samples,
                    failed_samples = EXCLUDED.failed_samples,
                    avg_exact_match_score = EXCLUDED.avg_exact_match_score,
                    avg_execution_accuracy_score = EXCLUDED.avg_execution_accuracy_score,
                    avg_result_similarity_score = EXCLUDED.avg_result_similarity_score,
                    avg_overall_score = EXCLUDED.avg_overall_score,
                    status = EXCLUDED.status,
                    completed_at = EXCLUDED.completed_at,
                    updated_at = EXCLUDED.updated_at
                """
                
                now = datetime.now()
                values = (
                    batch_id, batch_name, total_samples, completed_samples, failed_samples,
                    avg_exact_match, avg_execution, avg_similarity, avg_overall,
                    'completed', now, now
                )
                
                cursor.execute(upsert_sql, values)
                self.connection.commit()
                logger.info(f"更新批次汇总: {batch_id}")
                
        except Exception as e:
            logger.error(f"更新批次汇总失败: {e}")
            self.connection.rollback()


class Text2SQLAPIClient:
    """Text2SQL API客户端"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
    
    def generate_sql(self, user_question: str) -> Tuple[bool, str, Dict]:
        """调用API生成SQL"""
        try:
            payload = {
                "userQuestion": user_question
            }
            
            response = requests.post(
                self.config['url'],
                headers=self.config['headers'],
                json=payload,
                timeout=self.config['timeout']
            )
            
            if response.status_code == 200:
                result = response.json()
                generated_sql = result.get('sql', '')
                return True, generated_sql, result
            else:
                error_msg = f"API调用失败，状态码: {response.status_code}, 响应: {response.text}"
                logger.error(error_msg)
                return False, "", {"error": error_msg}
                
        except Exception as e:
            error_msg = f"API调用异常: {e}"
            logger.error(error_msg)
            return False, "", {"error": error_msg}


class EvaluationProcessor:
    """评估处理器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager(DATABASE_CONFIG)
        self.api_client = Text2SQLAPIClient(TEXT2SQL_API_CONFIG)
        from config.api_config import DATABASE_CONFIG as DC
        # 初始化评估器
        self.evaluators = {
            'exact_match': ExactMatchEvaluator(),
            'execution_accuracy': ExecutionAccuracyEvaluator(DC),
            'result_similarity': ResultSetSimilarityAdapter(DC)
        }
        
        logger.info("评估处理器初始化完成")
    
    def process_records(self, limit: int = 100, batch_name: str = None) -> bool:
        """处理评估记录"""
        # 连接数据库
        if not self.db_manager.connect():
            return False
        
        try:
            # 查询记录
            records_data = self.db_manager.query_evaluation_records(limit)
            if not records_data:
                logger.warning("没有找到需要处理的记录")
                return True
            
            # 生成批次ID
            batch_id = f"{int(time.time())}{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            if not batch_name:
                batch_name = f"自动评估批次_{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            
            logger.info(f"开始处理 {len(records_data)} 条记录，批次ID: {batch_id}")
            
            # 处理每条记录
            processed_records = []
            for i, record_data in enumerate(records_data, 1):
                logger.info(f"处理第 {i}/{len(records_data)} 条记录")
                
                record = EvaluationRecord(
                    record_id=record_data['record_id'],
                    user_question=record_data['user_question'],
                    expect_sql=record_data['expect_sql'],
                    actual_sql=record_data['actual_sql']
                )
                
                start_time = time.time()
                
                # 如果没有actual_sql，调用API生成
                if not record.actual_sql.strip():
                    success, generated_sql, api_response = self.api_client.generate_sql(record.user_question)
                    if success and api_response["data"]["success"]:
                        record.generated_sql = api_response["data"]["sql"]
                        record.actual_sql = api_response["data"]["sql"]  # 使用生成的SQL作为actual_sql
                        record.api_response = api_response
                        clean_sql = re.sub(r'\s+', ' ', record.generated_sql).strip()
                        logger.info("user_question:%s,API生成SQL成功: %s", record.user_question, clean_sql)
                    else:
                        record.error_message = f"API调用失败: {api_response.get('error', '未知错误')}"
                        logger.error(record.error_message)
                        continue
                
                # 进行评估
                if record.actual_sql.strip():
                    evaluation_results = self.evaluate_record(record)
                    record.evaluation_results = evaluation_results
                
                # 计算处理时间
                record.processing_time_ms = int((time.time() - start_time) * 1000)
                
                # 存储结果
                if self.db_manager.insert_evaluation_result(batch_id, record):
                    logger.info(f"记录 {record.record_id} 评估结果已保存")
                else:
                    logger.error(f"记录 {record.record_id} 评估结果保存失败")
                
                processed_records.append(record)
            
            # 更新批次汇总
            self.db_manager.update_batch_summary(batch_id, batch_name, processed_records)
            
            # 输出统计信息
            self.print_summary(processed_records)
            
            return True
            
        finally:
            self.db_manager.disconnect()
    
    def evaluate_single_record(self, record_id: int, save_result: bool = False, batch_name: str = None) -> Optional[EvaluationRecord]:
        """Evaluate a single record by id without running a full batch."""
        if not self.db_manager.connect():
            return None

        try:
            record_data = self.db_manager.query_record_by_id(record_id)
            if not record_data:
                return None

            record = EvaluationRecord(
                record_id=record_data['record_id'],
                user_question=record_data['user_question'],
                expect_sql=record_data['expect_sql'],
                actual_sql=record_data['actual_sql']
            )

            start_time = time.time()

            if not record.actual_sql.strip():
                success, generated_sql, api_response = self.api_client.generate_sql(record.user_question)
                if success and api_response.get("data", {}).get("success"):
                    record.generated_sql = api_response["data"].get("sql", "")
                    record.actual_sql = record.generated_sql
                    record.api_response = api_response
                    clean_sql = re.sub(r'\s+', ' ', record.actual_sql).strip()
                    logger.info("记录 %s API 生成 SQL 成功: %s", record.record_id, clean_sql)
                else:
                    record.error_message = f"API 调用失败: {api_response.get('error', 'unknown error')}"
                    logger.error(record.error_message)
                    return record

            if record.actual_sql.strip():
                record.evaluation_results = self.evaluate_record(record)

            record.processing_time_ms = int((time.time() - start_time) * 1000)

            if save_result and record.evaluation_results:
                batch_id = batch_name or f"single_eval_{record.record_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
                resolved_batch_name = batch_name or f"Single Evaluation {record.record_id}"
                if self.db_manager.insert_evaluation_result(batch_id, record):
                    self.db_manager.update_batch_summary(batch_id, resolved_batch_name, [record])
                    logger.info("单条评估结果已保存: %s", record.record_id)
                else:
                    logger.warning("单条评估结果保存失败: %s", record.record_id)

            return record
        finally:
            self.db_manager.disconnect()

    def print_single_record_result(self, record: EvaluationRecord):
        """Print evaluation details for a single record."""
        print(f"Record ID: {record.record_id}")
        print("-" * 60)
        print(f"Question: {record.user_question}")
        print(f"Expected SQL: {record.expect_sql}")
        print(f"Actual SQL: {record.actual_sql}")

        if record.evaluation_results:
            print("-" * 60)
            for name, result in record.evaluation_results.items():
                score = result.get('score') if isinstance(result, dict) else None
                if isinstance(score, (int, float)):
                    print(f"{name}: {score:.4f}")
                else:
                    print(f"{name}: {score}")
            print("-" * 60)
            print(f"Processing time: {record.processing_time_ms} ms")
        else:
            print("No evaluation results available.")
        print("=" * 60)

    def evaluate_record(self, record: EvaluationRecord) -> Dict[str, Any]:
        """评估单条记录"""
        results = {}
        
        try:
            # 精确匹配评估
            exact_match_result = self.evaluators['exact_match'].evaluate(
                record.expect_sql, record.actual_sql, record.user_question
            )
            results['exact_match'] = exact_match_result
            logger.debug(f"精确匹配评估完成: {exact_match_result.get('score', 0.0)}")
            
        except Exception as e:
            logger.error(f"精确匹配评估失败: {e}")
            results['exact_match'] = {'score': 0.0, 'error': str(e)}
        
        try:
            # 执行准确性评估
            execution_result = self.evaluators['execution_accuracy'].evaluate(
                record.expect_sql, record.actual_sql, record.user_question
            )
            results['execution_accuracy'] = execution_result
            logger.debug(f"执行准确性评估完成: {execution_result.get('score', 0.0)}")

        except Exception as e:
            logger.error(f"执行准确性评估失败: {e}")
            results['execution_accuracy'] = {'score': 0.0, 'error': str(e)}
        
        try:
            # 结果集相似度评估
            similarity_result = self.evaluators['result_similarity'].evaluate(
                record.expect_sql, record.actual_sql, record.user_question
            )
            results['result_similarity'] = similarity_result
            logger.debug(f"结果集相似度评估完成: {similarity_result.get('score', 0.0)}")
            
        except Exception as e:
            logger.error(f"结果集相似度评估失败: {e}")
            results['result_similarity'] = {'score': 0.0, 'error': str(e)}
        
        return results
    
    def print_summary(self, records: List[EvaluationRecord]):
        """打印处理摘要"""
        total_records = len(records)
        successful_evaluations = len([r for r in records if r.evaluation_results])
        failed_evaluations = total_records - successful_evaluations
        
        if successful_evaluations > 0:
            # 计算平均分数
            avg_exact_match = sum(
                r.evaluation_results.get('exact_match', {}).get('score', 0.0) 
                for r in records if r.evaluation_results
            ) / successful_evaluations
            
            avg_execution = sum(
                r.evaluation_results.get('execution_accuracy', {}).get('score', 0.0) 
                for r in records if r.evaluation_results
            ) / successful_evaluations
            
            avg_similarity = sum(
                r.evaluation_results.get('result_similarity', {}).get('score', 0.0) 
                for r in records if r.evaluation_results
            ) / successful_evaluations
            
            avg_overall = (avg_exact_match + avg_execution + avg_similarity) / 3.0
        else:
            avg_exact_match = avg_execution = avg_similarity = avg_overall = 0.0
        
        print("\n" + "="*60)
        print("Text2SQL评估处理摘要")
        print("="*60)
        print(f"总记录数: {total_records}")
        print(f"成功评估: {successful_evaluations}")
        print(f"失败评估: {failed_evaluations}")
        print(f"成功率: {successful_evaluations/total_records*100:.1f}%")
        print("-"*60)
        print(f"平均精确匹配分数: {avg_exact_match:.4f}")
        print(f"平均执行准确性分数: {avg_execution:.4f}")
        print(f"平均结果集相似度分数: {avg_similarity:.4f}")
        print(f"平均综合分数: {avg_overall:.4f}")
        print("="*60)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Text2SQL评估处理器')
    parser.add_argument('--limit', type=int, default=100, help='处理记录数量限制')
    parser.add_argument('--batch-name', type=str, help='批次名称')
    parser.add_argument('--record-id', type=int, help='仅评估指定记录 ID')
    parser.add_argument('--save-result', action='store_true', help='在单条评估时保存结果到数据库')

    args = parser.parse_args()

    
    logger.info("启动Text2SQL评估处理器")
    
    processor = EvaluationProcessor()

    if args.record_id is not None:
        record = processor.evaluate_single_record(
            record_id=args.record_id,
            save_result=args.save_result,
            batch_name=args.batch_name
        )
        if not record:
            logger.error("未找到指定的评估记录")
            sys.exit(1)

        processor.print_single_record_result(record)

        if not record.evaluation_results:
            logger.error("评估未成功，未生成结果")
            sys.exit(1)

        sys.exit(0)

    success = processor.process_records(
        limit=args.limit,
        batch_name=args.batch_name
    )

    if success:
        logger.info("评估处理完成")
    else:
        logger.error("评估处理失败")
        sys.exit(1)


if __name__ == "__main__":
    main()