"""NL2SQL 评估框架核心实现。"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

import pandas as pd

from ..evaluators.base_evaluator import BaseEvaluator
from .database_manager import DatabaseManager
from .exceptions import DatabaseConnectionError, RepositoryError
from .models import (
    BatchSummary,
    DEFAULT_METRIC_WEIGHTS,
    EvaluationResult,
    EvaluationSample,
    EvaluatorOutcome,
)
from .repository import EvaluationRepository

logger = logging.getLogger(__name__)

__all__ = ["NL2SQLEvaluationFramework", "BaseEvaluator"]


class NL2SQLEvaluationFramework:
    """自然语言转 SQL 评估框架。

    该类负责协调评估器、数据加载以及结果的统计与持久化逻辑。
    """

    def __init__(
        self,
        evaluators: Optional[Sequence[BaseEvaluator]] = None,
        db_manager: Optional[DatabaseManager] = None,
        metric_weights: Optional[Mapping[str, float]] = None,
        evaluator_version: str = "v1.0",
    ) -> None:
        self.evaluators: List[BaseEvaluator] = list(evaluators) if evaluators else []
        self.db_manager = db_manager or DatabaseManager()
        self.repository = EvaluationRepository(self.db_manager)
        self.metric_weights: Dict[str, float] = dict(DEFAULT_METRIC_WEIGHTS)
        if metric_weights:
            self.metric_weights.update(metric_weights)
        self.evaluator_version = evaluator_version
        self.results: List[EvaluationResult] = []

    # ------------------------------------------------------------------
    # 评估器管理
    # ------------------------------------------------------------------
    def add_evaluator(self, evaluator: BaseEvaluator) -> None:
        """向框架中注册新的评估器。"""

        self.evaluators.append(evaluator)
        logger.info("已添加评估器: %s", evaluator.name)

    # ------------------------------------------------------------------
    # 数据加载
    # ------------------------------------------------------------------
    def load_data_from_database(
        self,
        limit: Optional[int] = None,
        status_filter: Optional[str] = None,
        as_samples: bool = False,
    ) -> List[Any]:
        """从数据库加载评估样本。"""

        try:
            samples = self.repository.load_samples(limit=limit, status_filter=status_filter)
        except (DatabaseConnectionError, RepositoryError) as exc:
            logger.error("从数据库加载数据失败: %s", exc)
            return []

        if as_samples:
            return samples
        return [sample.to_dict() for sample in samples]

    def load_data_from_csv(self, csv_path: str, as_samples: bool = False) -> List[Any]:
        """从 CSV 文件加载样本数据。"""

        try:
            df = pd.read_csv(csv_path, encoding="utf-8")
        except Exception as exc:  # pylint: disable=broad-except
            logger.error("加载 CSV 文件失败: %s", exc)
            raise

        required_columns = {"user_question", "expect_sql", "actual_sql"}
        if missing := required_columns - set(df.columns):
            raise ValueError(f"CSV 文件缺少必要列: {sorted(missing)}")

        samples = [
            EvaluationSample(
                question=str(row["user_question"]).strip(),
                expected_sql=str(row["expect_sql"]).strip(),
                actual_sql=str(row["actual_sql"]).strip(),
            )
            for _, row in df.iterrows()
        ]

        logger.info("成功加载 CSV 文件 %s，共 %s 条记录", csv_path, len(samples))
        if as_samples:
            return samples
        return [sample.to_dict() for sample in samples]

    # ------------------------------------------------------------------
    # 评估执行
    # ------------------------------------------------------------------
    def evaluate_dataset(
        self,
        data: Sequence[Any],
        batch_name: Optional[str] = None,
        save_to_db: bool = True,
    ) -> Dict[str, Any]:
        """评估一个完整数据集并返回统计结果。"""

        if not self.evaluators:
            raise ValueError("请先添加至少一个评估器")

        samples = [self._ensure_sample(item) for item in data]
        batch_id = f"{str(uuid.uuid4())[:8]}{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        if save_to_db:
            try:
                self.repository.create_batch(
                    batch_id=batch_id,
                    batch_name=batch_name or f"Batch_{batch_id}",
                    total_samples=len(samples),
                    evaluator_version=self.evaluator_version,
                )
            except (DatabaseConnectionError, RepositoryError) as exc:
                logger.error("创建评估批次失败: %s", exc)

        all_results: List[EvaluationResult] = []
        completed_count = 0
        failed_count = 0

        for index, sample in enumerate(samples, start=1):
            logger.info("评估第 %s/%s 条记录", index, len(samples))

            outcomes: List[EvaluatorOutcome] = []
            evaluation_success = True
            evaluated_sql = sample.generated_sql or sample.actual_sql

            for evaluator in self.evaluators:
                try:
                    raw_result = evaluator.evaluate(
                        sample.expected_sql,
                        evaluated_sql,
                        sample.question,
                    )
                    outcome = self._build_outcome(evaluator, raw_result)
                except Exception as exc:  # pylint: disable=broad-except
                    logger.error("评估器 %s 评估失败: %s", evaluator.name, exc)
                    outcome = EvaluatorOutcome(name=evaluator.name, error=str(exc))
                    evaluation_success = False

                outcomes.append(outcome)

            result = EvaluationResult(sample=sample, outcomes=outcomes)
            all_results.append(result)

            if evaluation_success and not result.has_errors:
                completed_count += 1
            else:
                failed_count += 1

            if save_to_db:
                try:
                    self.repository.save_result(
                        batch_id=batch_id,
                        result=result,
                        metric_weights=self.metric_weights,
                        evaluator_version=self.evaluator_version,
                    )
                except (DatabaseConnectionError, RepositoryError) as exc:
                    logger.error("保存评估结果失败: %s", exc)

        summary = BatchSummary.from_results(all_results)

        if save_to_db:
            metric_stats = self._compute_metric_statistics(all_results)
            overall_stats = self._compute_overall_scores(all_results)
            try:
                self.repository.update_batch_summary(
                    batch_id=batch_id,
                    completed_count=completed_count,
                    failed_count=failed_count,
                    metric_statistics=metric_stats,
                    overall_scores=overall_stats,
                )
            except (DatabaseConnectionError, RepositoryError) as exc:
                logger.error("更新批次汇总失败: %s", exc)

        self.results = all_results
        return {
            "batch_id": batch_id,
            "summary": summary.to_dict(),
            "detailed_results": [result.to_dict() for result in all_results],
            "evaluation_time": datetime.now().isoformat(),
        }

    # ------------------------------------------------------------------
    # 查询接口
    # ------------------------------------------------------------------
    def query_evaluation_results(
        self,
        batch_id: Optional[str] = None,
        limit: int = 100,
        min_score: Optional[float] = None,
        status: str = "completed",
    ) -> List[Dict[str, Any]]:
        """查询评估结果。"""

        try:
            return self.repository.query_results(batch_id, limit, min_score, status)
        except (DatabaseConnectionError, RepositoryError) as exc:
            logger.error("查询评估结果失败: %s", exc)
            return []

    def get_batch_summary(
        self,
        batch_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """查询批次汇总信息。"""

        try:
            return self.repository.get_batch_summary(batch_id, limit)
        except (DatabaseConnectionError, RepositoryError) as exc:
            logger.error("获取批次汇总失败: %s", exc)
            return []

    # ------------------------------------------------------------------
    # 结果输出
    # ------------------------------------------------------------------
    def save_results(self, results: Dict[str, Any], output_path: str) -> None:
        """将评估结果写入 JSON 文件。"""

        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(results, file, ensure_ascii=False, indent=2)
        logger.info("评估结果已保存到: %s", output_path)

    def generate_report(self, results: Dict[str, Any], report_path: str) -> None:
        """生成 Markdown 格式的评估报告。"""

        with open(report_path, "w", encoding="utf-8") as file:
            file.write("# NL2SQL评估报告\n\n")
            file.write(f"评估时间: {results['evaluation_time']}\n")
            file.write(f"总样本数: {results['summary']['total_samples']}\n\n")

            file.write("## 评估器统计\n\n")
            for evaluator_name, stats in results["summary"]["evaluator_stats"].items():
                file.write(f"### {evaluator_name}\n")
                file.write(f"- 平均分数: {stats['average_score']:.4f}\n")
                file.write(f"- 最高分数: {stats['max_score']:.4f}\n")
                file.write(f"- 最低分数: {stats['min_score']:.4f}\n")
                file.write(f"- 成功率: {stats['success_rate']:.2%}\n")
                file.write(
                    f"- 成功评估数: {stats['successful_evaluations']}/{stats['total_evaluations']}\n\n"
                )

            file.write("## 详细评估结果\n\n")
            for index, result in enumerate(results["detailed_results"], start=1):
                file.write(f"### 样本 {index}\n")
                file.write(f"**问题**: {result['question']}\n\n")
                file.write(f"**期望SQL**: \n```sql\n{result['expected_sql']}\n```\n\n")
                file.write(f"**实际SQL**: \n```sql\n{result['actual_sql']}\n```\n\n")

                file.write("**评估结果**:\n")
                for eval_name, eval_result in result["evaluations"].items():
                    if eval_result.get("error"):
                        file.write(f"- {eval_name}: 错误 - {eval_result['error']}\n")
                    else:
                        score = eval_result.get("score", 0.0)
                        details = eval_result.get("details")
                        if details:
                            file.write(f"- {eval_name}: {score:.4f} ({details})\n")
                        else:
                            file.write(f"- {eval_name}: {score:.4f}\n")
                file.write("\n")

        logger.info("评估报告已生成: %s", report_path)

    # ------------------------------------------------------------------
    # 内部辅助方法
    # ------------------------------------------------------------------
    def _ensure_sample(self, item: Any) -> EvaluationSample:
        if isinstance(item, EvaluationSample):
            return item
        if isinstance(item, dict):
            return EvaluationSample.from_dict(item)
        raise TypeError("无法识别的评估数据格式")

    def _build_outcome(self, evaluator: BaseEvaluator, raw_result: Any) -> EvaluatorOutcome:
        if isinstance(raw_result, (int, float)):
            return EvaluatorOutcome(name=evaluator.name, score=float(raw_result))

        if isinstance(raw_result, dict):
            score = float(raw_result.get("score", 0.0))
            error = raw_result.get("error")
            details = {k: v for k, v in raw_result.items() if k not in {"score", "error"}}
            return EvaluatorOutcome(name=evaluator.name, score=score, details=details, error=error)

        return EvaluatorOutcome(
            name=evaluator.name,
            score=0.0,
            details={"raw_result": raw_result},
            error="未知的评估结果格式",
        )

    def _compute_metric_statistics(self, results: Iterable[EvaluationResult]) -> Dict[str, Dict[str, float]]:
        metrics: Dict[str, List[float]] = {}
        for result in results:
            for metric, score in result.scores_by_metric().items():
                metrics.setdefault(metric, []).append(score)

        stats: Dict[str, Dict[str, float]] = {}
        for metric, values in metrics.items():
            if not values:
                continue
            stats[metric] = {
                "average": sum(values) / len(values),
                "max": max(values),
            }
        return stats

    def _compute_overall_scores(self, results: Iterable[EvaluationResult]) -> Dict[str, float]:
        scores = [result.overall_score(self.metric_weights) for result in results if not result.has_errors]
        if not scores:
            return {"average": 0.0, "max": 0.0}
        return {
            "average": sum(scores) / len(scores),
            "max": max(scores),
        }


if __name__ == "__main__":
    framework = NL2SQLEvaluationFramework()
    print("NL2SQL评估框架已初始化，请使用 add_evaluator() 添加评估器。")
