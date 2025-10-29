"""评估结果持久化仓储。

该模块将数据库访问逻辑从评估框架中解耦，使得核心流程更专注于
业务逻辑，同时也方便在后续替换存储介质或编写测试替身。"""

from __future__ import annotations

import json
import logging
from contextlib import contextmanager
from typing import Any, Dict, List, Mapping, Optional

from .database_manager import DatabaseManager
from .exceptions import DatabaseConnectionError, RepositoryError
from .models import EvaluationResult, EvaluationSample

logger = logging.getLogger(__name__)


class EvaluationRepository:
    """封装评估相关的数据库操作。"""

    def __init__(self, db_manager: DatabaseManager):
        self._db_manager = db_manager

    @contextmanager
    def _connection(self):
        if not self._db_manager.connect():
            raise DatabaseConnectionError("无法连接数据库")

        try:
            yield
        finally:
            self._db_manager.disconnect()

    def load_samples(self, limit: Optional[int] = None, status_filter: Optional[str] = None) -> List[EvaluationSample]:
        with self._connection():
            records = self._db_manager.fetch_records(
                table_name="text2sql_evaluation_records",
                limit=limit,
                status_filter=status_filter,
            )
        logger.debug("加载评估样本: %s 条", len(records))
        return [EvaluationSample.from_dict(record) for record in records]

    def create_batch(self, batch_id: str, batch_name: str, total_samples: int, evaluator_version: str) -> None:
        query = """
            INSERT INTO nl2sql_evaluation_batch_summary
            (batch_id, batch_name, total_samples, status, evaluator_version)
            VALUES (%s, %s, %s, %s, %s)
        """

        with self._connection():
            success = self._db_manager.execute_query(
                query,
                [batch_id, batch_name or f"Batch_{batch_id}", total_samples, "running", evaluator_version],
            )

        if not success:
            raise RepositoryError("创建评估批次失败")
        logger.info("已创建评估批次 %s", batch_id)

    def save_result(
        self,
        batch_id: str,
        result: EvaluationResult,
        metric_weights: Mapping[str, float],
        evaluator_version: str,
    ) -> None:
        scores = result.scores_by_metric()
        details = result.details_by_metric()
        overall = result.overall_score(metric_weights)

        query = """
            INSERT INTO nl2sql_evaluation_results
            (evaluation_batch_id, source_record_id, user_question, expect_sql,
             actual_sql, generated_sql, exact_match_score, execution_accuracy_score,
             result_similarity_score, semantic_similarity_score, exact_match_details,
             execution_details, similarity_details, overall_score, evaluation_status,
             evaluator_version)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        payload = [
            batch_id,
            result.sample.identifier,
            result.sample.question,
            result.sample.expected_sql,
            result.sample.actual_sql,
            result.sample.generated_sql,
            scores.get("exact_match", 0.0),
            scores.get("execution_accuracy", 0.0),
            scores.get("result_similarity", 0.0),
            scores.get("semantic_similarity", 0.0),
            json.dumps(details.get("exact_match", {}), ensure_ascii=False),
            json.dumps(details.get("execution_accuracy", {}), ensure_ascii=False),
            json.dumps(details.get("result_similarity", {}), ensure_ascii=False),
            overall,
            "completed" if not result.has_errors else "failed",
            evaluator_version,
        ]

        with self._connection():
            success = self._db_manager.execute_query(query, payload)

        if not success:
            raise RepositoryError("保存评估结果失败")
        logger.debug("保存评估结果成功: batch=%s, record=%s", batch_id, result.sample.identifier)

    def update_batch_summary(
        self,
        batch_id: str,
        completed_count: int,
        failed_count: int,
        metric_statistics: Mapping[str, Mapping[str, float]],
        overall_scores: Mapping[str, float],
    ) -> None:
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

        metrics = metric_statistics
        payload = [
            completed_count,
            failed_count,
            metrics.get("exact_match", {}).get("average", 0.0),
            metrics.get("execution_accuracy", {}).get("average", 0.0),
            metrics.get("result_similarity", {}).get("average", 0.0),
            overall_scores.get("average", 0.0),
            metrics.get("exact_match", {}).get("max", 0.0),
            metrics.get("execution_accuracy", {}).get("max", 0.0),
            metrics.get("result_similarity", {}).get("max", 0.0),
            overall_scores.get("max", 0.0),
            "completed",
            batch_id,
        ]

        with self._connection():
            success = self._db_manager.execute_query(query, payload)

        if not success:
            raise RepositoryError("更新批次汇总失败")
        logger.info("批次 %s 汇总信息已更新", batch_id)

    def query_results(
        self,
        batch_id: Optional[str],
        limit: int,
        min_score: Optional[float],
        status: str,
    ) -> List[Dict[str, Any]]:
        conditions = ["evaluation_status = %s"]
        params: List[Any] = [status]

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

        with self._connection():
            rows = self._db_manager.fetch_all(query, params)

        formatted_results = []
        for row in rows:
            formatted_results.append(
                {
                    "evaluation_id": row[0],
                    "batch_id": row[1],
                    "source_record_id": row[2],
                    "question": row[3],
                    "expected_sql": row[4],
                    "actual_sql": row[5],
                    "generated_sql": row[6],
                    "scores": {
                        "exact_match": row[7],
                        "execution_accuracy": row[8],
                        "result_similarity": row[9],
                        "overall": row[10],
                    },
                    "details": {
                        "exact_match": json.loads(row[11]) if row[11] else {},
                        "execution": json.loads(row[12]) if row[12] else {},
                        "similarity": json.loads(row[13]) if row[13] else {},
                    },
                    "created_at": row[14],
                }
            )

        logger.debug("查询到 %s 条评估结果", len(formatted_results))
        return formatted_results

    def get_batch_summary(self, batch_id: Optional[str], limit: int) -> List[Dict[str, Any]]:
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
            params: List[Any] = [batch_id]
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

        with self._connection():
            rows = self._db_manager.fetch_all(query, params)

        summaries = []
        for row in rows:
            summaries.append(
                {
                    "batch_id": row[0],
                    "batch_name": row[1],
                    "total_samples": row[2],
                    "completed_samples": row[3],
                    "failed_samples": row[4],
                    "avg_scores": {
                        "exact_match": row[5],
                        "execution_accuracy": row[6],
                        "result_similarity": row[7],
                        "overall": row[8],
                    },
                    "max_scores": {
                        "exact_match": row[9],
                        "execution_accuracy": row[10],
                        "result_similarity": row[11],
                        "overall": row[12],
                    },
                    "status": row[13],
                    "created_at": row[14],
                    "completed_at": row[15],
                }
            )

        logger.debug("获取到 %s 条批次汇总记录", len(summaries))
        return summaries
