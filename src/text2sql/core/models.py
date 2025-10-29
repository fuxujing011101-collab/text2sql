"""核心数据模型。

该模块定义了框架在内部流转时使用的数据结构，使用 dataclass 保证
类型安全和可读性，便于在不同模块之间传递统一的数据。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Mapping, Optional


DEFAULT_METRIC_WEIGHTS: Mapping[str, float] = {
    "exact_match": 0.4,
    "execution_accuracy": 0.4,
    "result_similarity": 0.2,
}


@dataclass
class EvaluationSample:
    """表示一条待评估的数据样本。"""

    question: str
    expected_sql: str
    actual_sql: str = ""
    generated_sql: str = ""
    identifier: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "EvaluationSample":
        """根据原始字典构造样本对象。"""

        metadata = dict(payload)
        return cls(
            question=str(payload.get("question", "")),
            expected_sql=str(payload.get("expected_sql", "")),
            actual_sql=str(payload.get("actual_sql", "")),
            generated_sql=str(payload.get("generated_sql", "")),
            identifier=payload.get("id"),
            metadata=metadata,
        )

    def to_dict(self) -> Dict[str, Any]:
        """将样本转换为通用字典格式。"""

        data = dict(self.metadata)
        data.update(
            {
                "id": self.identifier,
                "question": self.question,
                "expected_sql": self.expected_sql,
                "actual_sql": self.actual_sql,
                "generated_sql": self.generated_sql,
            }
        )
        return data


@dataclass
class EvaluatorOutcome:
    """评估器执行的结果。"""

    name: str
    score: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None

    @property
    def successful(self) -> bool:
        """评估是否成功。"""

        return self.error is None

    @property
    def metric(self) -> Optional[str]:
        """根据评估器名称推断指标类型。"""

        name = self.name.lower()
        if "exact" in name:
            return "exact_match"
        if "execution" in name or "accuracy" in name:
            return "execution_accuracy"
        if "similarity" in name:
            return "result_similarity"
        if "semantic" in name:
            return "semantic_similarity"
        return None

    def as_dict(self) -> Dict[str, Any]:
        """转换为对外暴露的字典格式。"""

        payload = {"score": self.score}
        if self.details:
            payload["details"] = self.details
        if self.error:
            payload["error"] = self.error
        return payload


@dataclass
class EvaluationResult:
    """单条样本的评估结果。"""

    sample: EvaluationSample
    outcomes: List[EvaluatorOutcome] = field(default_factory=list)

    @property
    def has_errors(self) -> bool:
        """是否存在失败的评估结果。"""

        return any(not outcome.successful for outcome in self.outcomes)

    def to_dict(self) -> Dict[str, Any]:
        """转换为原有的字典输出格式。"""

        payload = self.sample.to_dict()
        payload["evaluations"] = {
            outcome.name: outcome.as_dict() for outcome in self.outcomes
        }
        return payload

    def scores_by_metric(self) -> Dict[str, float]:
        """返回以指标名为键的得分。"""

        scores: Dict[str, float] = {}
        for outcome in self.outcomes:
            if outcome.successful and outcome.metric:
                scores[outcome.metric] = outcome.score
        return scores

    def details_by_metric(self) -> Dict[str, Dict[str, Any]]:
        """返回各指标对应的详细信息。"""

        details: Dict[str, Dict[str, Any]] = {}
        for outcome in self.outcomes:
            if outcome.successful and outcome.metric:
                details[outcome.metric] = outcome.details
        return details

    def overall_score(self, weights: Mapping[str, float] = DEFAULT_METRIC_WEIGHTS) -> float:
        """按照权重计算综合得分。"""

        scores = self.scores_by_metric()
        return sum(scores.get(metric, 0.0) * weight for metric, weight in weights.items())


@dataclass
class BatchSummary:
    """评估批次的统计信息。"""

    total_samples: int
    evaluator_stats: Dict[str, Dict[str, Any]]

    @classmethod
    def from_results(cls, results: Iterable[EvaluationResult]) -> "BatchSummary":
        results_list = list(results)
        stats: Dict[str, Dict[str, Any]] = {}

        for result in results_list:
            for outcome in result.outcomes:
                name = outcome.name
                entry = stats.setdefault(
                    name,
                    {
                        "scores": [],
                        "successful": 0,
                    },
                )
                if outcome.successful:
                    entry["scores"].append(outcome.score)
                    entry["successful"] += 1

        evaluator_stats: Dict[str, Dict[str, Any]] = {}
        total = len(results_list)
        for name, value in stats.items():
            scores = value["scores"]
            successful = value["successful"]
            evaluator_stats[name] = {
                "average_score": sum(scores) / len(scores) if scores else 0.0,
                "max_score": max(scores) if scores else 0.0,
                "min_score": min(scores) if scores else 0.0,
                "success_rate": successful / total if total else 0.0,
                "total_evaluations": total,
                "successful_evaluations": successful,
            }

        # 对于没有成功样本的评估器仍需保证条目存在
        evaluated_names = {outcome.name for result in results_list for outcome in result.outcomes}
        for name in evaluated_names - evaluator_stats.keys():
            evaluator_stats[name] = {
                "average_score": 0.0,
                "max_score": 0.0,
                "min_score": 0.0,
                "success_rate": 0.0,
                "total_evaluations": total,
                "successful_evaluations": 0,
            }

        return cls(total_samples=total, evaluator_stats=evaluator_stats)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_samples": self.total_samples,
            "evaluator_stats": self.evaluator_stats,
        }
