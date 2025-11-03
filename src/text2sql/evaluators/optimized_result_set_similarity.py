#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
优化的结果集相似度计算器
使用余弦相似度和向量化技术，大幅提升大型结果集的比较性能
"""

import datetime
import logging
from collections import Counter
from decimal import Decimal
from typing import Dict, List, Tuple, Any, Optional, Union

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler, LabelEncoder

import hashlib
import json

logger = logging.getLogger(__name__)


class OptimizedResultSetSimilarity:
    """优化的结果集相似度计算器"""
    
    def __init__(self, 
                 use_tfidf: bool = True,
                 max_features: int = 10000,
                 ngram_range: Tuple[int, int] = (1, 2),
                 normalize_numeric: bool = True):
        """
        初始化优化的相似度计算器
        
        Args:
            use_tfidf: 是否使用TF-IDF向量化文本数据
            max_features: TF-IDF最大特征数
            ngram_range: N-gram范围
            normalize_numeric: 是否标准化数值数据
        """
        self.use_tfidf = use_tfidf
        self.max_features = max_features
        self.ngram_range = ngram_range
        self.normalize_numeric = normalize_numeric
        
        # 缓存向量化器和编码器
        self._vectorizers = {}
        self._encoders = {}
        self._scalers = {}
    
    def calculate_similarity(self, 
                           expect_df: pd.DataFrame, 
                           actual_df: pd.DataFrame,
                           weights: Dict[str, float] = None) -> Dict[str, float]:
        """
        计算两个DataFrame的整体相似度
        
        Args:
            expect_df: 期望的结果集
            actual_df: 实际的结果集
            weights: 各种相似度的权重 {'structure': 0.3, 'content': 0.5, 'size': 0.2}
            
        Returns:
            包含各种相似度分数的字典
        """
        if weights is None:
            weights = {'structure': 0.3, 'content': 0.5, 'size': 0.2}
        
        # 基本检查
        if expect_df is None or actual_df is None:
            return self._zero_similarity_result()
        
        if len(expect_df) == 0 and len(actual_df) == 0:
            return self._perfect_similarity_result()
        
        if len(expect_df) == 0 or len(actual_df) == 0:
            return self._zero_similarity_result()

        # 通过内容自动对齐列，缓解别名导致的结构差异
        actual_df_aligned, column_mapping = self._align_columns_by_content(expect_df, actual_df)
        
        # 计算结构相似度
        structure_sim = self._calculate_structure_similarity(expect_df, actual_df_aligned)
        
        # 如果结构完全不同，直接返回
        if structure_sim['column_similarity'] == 0:
            return self._zero_similarity_result()
        
        # 计算内容相似度
        content_sim = self._calculate_content_similarity_vectorized(expect_df, actual_df_aligned)
        
        # 计算大小相似度
        size_sim = self._calculate_size_similarity(expect_df, actual_df_aligned)
        
        # 综合相似度（权重调整以更好地反映整体差异）
        overall_similarity = (
            structure_sim['overall'] * weights['structure'] + 
            content_sim['overall'] * weights['content'] +
            size_sim * weights['size']
        )
        
        return {
            'overall_similarity': round(overall_similarity, 4),
            'structure_similarity': round(structure_sim['overall'], 4),
            'content_similarity': round(content_sim['overall'], 4),
            'size_similarity': round(size_sim, 4),
            'column_similarity': round(structure_sim['column_similarity'], 4),
            'row_count_similarity': round(structure_sim['row_count_similarity'], 4),
            'cosine_similarity': round(content_sim['cosine_similarity'], 4),
            'row_similarity': round(content_sim.get('row_similarity', 0.0), 4),
            'details': {
                'expect_shape': expect_df.shape,
                'actual_shape': actual_df_aligned.shape,
                'structure': structure_sim,
                'content': content_sim,
                'column_overlap': len(set(expect_df.columns) & set(actual_df.columns)),
                'total_columns': len(set(expect_df.columns) | set(actual_df.columns)),
                'row_overlap_ratio': content_sim.get('row_overlap_ratio'),
                'row_similarity': content_sim.get('row_similarity'),
                'column_alignment': column_mapping
            }
        }
    
    def _calculate_structure_similarity(self, 
                                      expect_df: pd.DataFrame, 
                                      actual_df: pd.DataFrame) -> Dict[str, float]:
        """计算结构相似度（考虑所有列）"""
        # 列名相似度
        expect_cols = set(expect_df.columns)
        actual_cols = set(actual_df.columns)
        
        common_cols = expect_cols & actual_cols
        all_cols = expect_cols | actual_cols
        
        # 列相似度：考虑所有列的重叠程度
        if not all_cols:
            column_similarity = 1.0
        else:
            column_similarity = len(common_cols) / len(all_cols)
        
        # 行数相似度
        expect_rows = len(expect_df)
        actual_rows = len(actual_df)
        
        if expect_rows == 0 and actual_rows == 0:
            row_count_similarity = 1.0
        elif expect_rows == 0 or actual_rows == 0:
            row_count_similarity = 0.0
        else:
            row_count_similarity = min(expect_rows, actual_rows) / max(expect_rows, actual_rows)
        
        # 数据类型相似度（仅对公共列）
        dtype_similarity = 0.0
        if common_cols:
            dtype_matches = 0
            for col in common_cols:
                expect_dtype = str(expect_df[col].dtype)
                actual_dtype = str(actual_df[col].dtype)
                if self._are_compatible_dtypes(expect_dtype, actual_dtype):
                    dtype_matches += 1
            dtype_similarity = dtype_matches / len(common_cols)
        
        # 计算整体结构相似度
        overall_structure = (column_similarity * 0.5 + 
                           row_count_similarity * 0.3 + 
                           dtype_similarity * 0.2)
        
        return {
            'overall': overall_structure,
            'column_similarity': column_similarity,
            'row_count_similarity': row_count_similarity,
            'dtype_similarity': dtype_similarity,
            'common_columns': list(common_cols),
            'total_columns': len(all_cols),
            'missing_in_expected': list(actual_cols - expect_cols),
            'missing_in_actual': list(expect_cols - actual_cols)
        }
    
    def _calculate_content_similarity_vectorized(self, 
                                               expect_df: pd.DataFrame, 
                                               actual_df: pd.DataFrame) -> Dict[str, float]:
        """Calculate overall content similarity across result sets."""
        expect_cols = set(expect_df.columns)
        actual_cols = set(actual_df.columns)
        all_cols = expect_cols | actual_cols

        if not all_cols:
            return {'overall': 0.0, 'cosine_similarity': 0.0, 'column_similarities': {}}

        expect_extended = expect_df.copy()
        actual_extended = actual_df.copy()

        for col in actual_cols - expect_cols:
            expect_extended[col] = None

        for col in expect_cols - actual_cols:
            actual_extended[col] = None

        all_cols_list = sorted(list(all_cols))
        expect_extended = expect_extended[all_cols_list]
        actual_extended = actual_extended[all_cols_list]

        column_similarities = {}
        cosine_similarities = []
        for col in all_cols_list:
            try:
                col_sim = self._calculate_column_similarity_vectorized(
                    expect_extended[col], actual_extended[col], col
                )
                column_similarities[col] = col_sim
                cosine_similarities.append(col_sim['cosine_similarity'])
            except Exception as e:
                logger.warning(f"Column {col} similarity calculation failed: {e}")
                column_similarities[col] = {'cosine_similarity': 0.0, 'method': 'error'}
                cosine_similarities.append(0.0)

        overall_cosine = float(np.mean(cosine_similarities)) if cosine_similarities else 0.0
        distribution_sim = self._calculate_distribution_similarity(expect_extended, actual_extended)
        row_similarity_info = self._calculate_row_similarity(expect_extended, actual_extended)
        row_similarity = row_similarity_info['similarity']
        structure_penalty = self._calculate_structure_penalty(expect_cols, actual_cols)

        overall_content = (
            overall_cosine * 0.4 +
            distribution_sim * 0.2 +
            row_similarity * 0.4
        ) * (1 - structure_penalty)
        overall_content = float(np.clip(overall_content, 0.0, 1.0))

        return {
            'overall': overall_content,
            'cosine_similarity': overall_cosine,
            'distribution_similarity': distribution_sim,
            'structure_penalty': structure_penalty,
            'row_similarity': row_similarity,
            'row_overlap_ratio': row_similarity_info['overlap_ratio'],
            'row_overlap_count': row_similarity_info['overlap_count'],
            'column_similarities': column_similarities
        }

    def _calculate_column_similarity_vectorized(self, 
                                              expect_series: pd.Series, 
                                              actual_series: pd.Series,
                                              col_name: str) -> Dict[str, Any]:
        """计算单列的向量化相似度"""
        # 处理缺失值
        expect_clean = expect_series.fillna('NULL')
        actual_clean = actual_series.fillna('NULL')
        
        # 判断数据类型
        if pd.api.types.is_numeric_dtype(expect_series) and pd.api.types.is_numeric_dtype(actual_series):
            return self._calculate_numeric_similarity(expect_clean, actual_clean, col_name)
        else:
            return self._calculate_text_similarity_tfidf(expect_clean, actual_clean, col_name)
    
    def _calculate_numeric_similarity(self, 
                                    expect_series: pd.Series, 
                                    actual_series: pd.Series,
                                    col_name: str) -> Dict[str, Any]:
        """Calculate similarity for numeric columns using distribution-aware features."""
        try:
            expect_numeric = pd.to_numeric(expect_series, errors='coerce').dropna()
            actual_numeric = pd.to_numeric(actual_series, errors='coerce').dropna()

            if expect_numeric.empty and actual_numeric.empty:
                return {
                    'cosine_similarity': 1.0,
                    'method': 'numeric_histogram',
                    'data_points': {'expected': 0, 'actual': 0},
                    'components': {'hist_cosine': 1.0, 'hist_overlap': 1.0, 'mean_similarity': 1.0, 'std_similarity': 1.0, 'quantile_similarity': 1.0}
                }

            if expect_numeric.empty or actual_numeric.empty:
                return {
                    'cosine_similarity': 0.0,
                    'method': 'numeric_histogram',
                    'data_points': {'expected': len(expect_numeric), 'actual': len(actual_numeric)},
                    'components': {'hist_cosine': 0.0, 'hist_overlap': 0.0, 'mean_similarity': 0.0, 'std_similarity': 0.0, 'quantile_similarity': 0.0}
                }

            combined = np.concatenate([expect_numeric.values, actual_numeric.values])
            unique_values = np.unique(combined)
            bin_count = int(np.clip(len(unique_values), 5, 30))

            if combined.min() == combined.max():
                width = max(abs(combined.min()), 1.0)
                bins = np.linspace(combined.min() - width, combined.max() + width, bin_count + 1)
            else:
                bins = np.linspace(combined.min(), combined.max(), bin_count + 1)

            expect_hist, _ = np.histogram(expect_numeric.values, bins=bins)
            actual_hist, _ = np.histogram(actual_numeric.values, bins=bins)

            expect_hist = expect_hist.astype(np.float64)
            actual_hist = actual_hist.astype(np.float64)
            hist_cosine = 0.0
            hist_overlap = 0.0
            if expect_hist.sum() > 0 and actual_hist.sum() > 0:
                expect_norm = expect_hist / expect_hist.sum()
                actual_norm = actual_hist / actual_hist.sum()
                hist_cosine = float(cosine_similarity([expect_norm], [actual_norm])[0][0])
                hist_overlap = float(np.minimum(expect_norm, actual_norm).sum())
                if np.isnan(hist_cosine):
                    hist_cosine = 0.0

            mean1 = float(expect_numeric.mean())
            mean2 = float(actual_numeric.mean())
            std1 = float(expect_numeric.std(ddof=0))
            std2 = float(actual_numeric.std(ddof=0))

            combined_std = float(np.std(combined)) or 1e-6
            mean_denominator = max(abs(mean1), abs(mean2), combined_std, 1e-6)
            std_denominator = max(std1, std2, combined_std, 1e-6)

            mean_similarity = max(0.0, 1 - abs(mean1 - mean2) / mean_denominator)
            std_similarity = max(0.0, 1 - abs(std1 - std2) / std_denominator)

            quantile_similarity = 0.0
            quantile_points = np.linspace(0.1, 0.9, 5)
            try:
                expect_quantiles = np.quantile(expect_numeric.values, quantile_points)
                actual_quantiles = np.quantile(actual_numeric.values, quantile_points)
                quantile_denominator = np.maximum(np.maximum(np.abs(expect_quantiles), np.abs(actual_quantiles)), 1e-6)
                quantile_diff = np.abs(expect_quantiles - actual_quantiles) / quantile_denominator
                quantile_similarity = float(np.clip(1 - np.mean(quantile_diff), 0.0, 1.0))
            except Exception:
                quantile_similarity = (mean_similarity + std_similarity) / 2

            combined_score = (
                hist_cosine * 0.5 +
                mean_similarity * 0.2 +
                std_similarity * 0.15 +
                quantile_similarity * 0.15
            )
            combined_score = float(np.clip(combined_score, 0.0, 1.0))

            return {
                'cosine_similarity': combined_score,
                'method': 'numeric_histogram',
                'data_points': {'expected': len(expect_numeric), 'actual': len(actual_numeric)},
                'components': {
                    'hist_cosine': hist_cosine,
                    'hist_overlap': hist_overlap,
                    'mean_similarity': mean_similarity,
                    'std_similarity': std_similarity,
                    'quantile_similarity': quantile_similarity
                }
            }

        except Exception as e:
            logger.warning(f"Numeric similarity calculation failed: {e}")
            return {'cosine_similarity': 0.0, 'method': 'numeric_error', 'error': str(e)}

    def _calculate_text_similarity_tfidf(self, 
                                       expect_series: pd.Series, 
                                       actual_series: pd.Series,
                                       col_name: str) -> Dict[str, Any]:
        """使用TF-IDF计算文本相似度"""
        try:
            # 转换为字符串
            expect_texts = expect_series.astype(str).tolist()
            actual_texts = actual_series.astype(str).tolist()
            
            # 合并所有文本用于训练向量化器
            all_texts = expect_texts + actual_texts
            
            if not all_texts or all(text.strip() == '' for text in all_texts):
                return {'cosine_similarity': 0.0, 'method': 'empty_text'}
            
            # 创建或获取TF-IDF向量化器
            vectorizer_key = f"{col_name}_tfidf"
            if vectorizer_key not in self._vectorizers:
                self._vectorizers[vectorizer_key] = TfidfVectorizer(
                    max_features=min(self.max_features, len(all_texts) * 10),
                    ngram_range=self.ngram_range,
                    stop_words=None,
                    lowercase=True,
                    token_pattern=r'\b\w+\b'
                )
            
            # 训练向量化器
            vectorizer = self._vectorizers[vectorizer_key]
            vectorizer.fit(all_texts)
            
            # 向量化期望和实际文本
            expect_vectors = vectorizer.transform(expect_texts)
            actual_vectors = vectorizer.transform(actual_texts)
            
            # 计算平均向量
            expect_mean_vector = expect_vectors.mean(axis=0)
            actual_mean_vector = actual_vectors.mean(axis=0)
            
            # 转换为numpy数组以避免matrix警告
            if hasattr(expect_mean_vector, 'A1'):
                expect_mean_vector = expect_mean_vector.A1
            if hasattr(actual_mean_vector, 'A1'):
                actual_mean_vector = actual_mean_vector.A1
            
            # 计算余弦相似度
            cosine_sim = cosine_similarity([expect_mean_vector], [actual_mean_vector])[0][0]
            
            # 处理NaN
            if np.isnan(cosine_sim):
                cosine_sim = 0.0
            
            return {
                'cosine_similarity': float(cosine_sim),
                'method': 'tfidf_cosine',
                'vocabulary_size': len(vectorizer.vocabulary_),
                'data_points': {'expected': len(expect_texts), 'actual': len(actual_texts)}
            }
            
        except Exception as e:
            logger.warning(f"TF-IDF相似度计算失败: {e}")
            return {'cosine_similarity': 0.0, 'method': 'tfidf_error', 'error': str(e)}
    
    def _calculate_structure_penalty(self, expect_cols: set, actual_cols: set) -> float:
        """计算结构差异惩罚"""
        if not expect_cols and not actual_cols:
            return 0.0
        
        # 计算列的交集和并集
        intersection = expect_cols & actual_cols
        union = expect_cols | actual_cols
        
        if not union:
            return 0.0
        
        # 结构相似度 = 交集 / 并集
        structure_similarity = len(intersection) / len(union)
        
        # 惩罚 = 1 - 相似度，但限制在合理范围内
        penalty = min(0.5, 1 - structure_similarity)  # 最大惩罚50%
        
        return penalty

    def _calculate_distribution_similarity(self, 
                                         expect_df: pd.DataFrame, 
                                         actual_df: pd.DataFrame) -> float:
        """计算数据分布相似度"""
        try:
            # 计算每列的统计特征
            expect_stats = self._get_dataframe_statistics(expect_df)
            actual_stats = self._get_dataframe_statistics(actual_df)
            
            # 计算统计特征的相似度
            similarities = []
            for col in expect_stats:
                if col in actual_stats:
                    col_sim = self._calculate_stats_similarity(expect_stats[col], actual_stats[col])
                    similarities.append(col_sim)
            
            return np.mean(similarities) if similarities else 0.0
            
        except Exception as e:
            logger.warning(f"分布相似度计算失败: {e}")
            return 0.0
    
    def _get_dataframe_statistics(self, df: pd.DataFrame) -> Dict[str, Dict]:
        """获取DataFrame的统计特征"""
        stats = {}
        for col in df.columns:
            try:
                if pd.api.types.is_numeric_dtype(df[col]):
                    # 数值列统计
                    stats[col] = {
                        'mean': float(df[col].mean()),
                        'std': float(df[col].std()),
                        'min': float(df[col].min()),
                        'max': float(df[col].max()),
                        'median': float(df[col].median()),
                        'type': 'numeric'
                    }
                else:
                    # 文本列统计
                    value_counts = df[col].value_counts()
                    stats[col] = {
                        'unique_count': len(value_counts),
                        'most_common': value_counts.head(5).to_dict(),
                        'null_count': int(df[col].isnull().sum()),
                        'type': 'categorical'
                    }
            except Exception as e:
                logger.warning(f"列 {col} 统计计算失败: {e}")
                stats[col] = {'type': 'error', 'error': str(e)}
        
        return stats
    
    def _calculate_stats_similarity(self, stats1: Dict, stats2: Dict) -> float:
        """计算统计特征相似度"""
        if stats1.get('type') != stats2.get('type'):
            return 0.0
        
        if stats1.get('type') == 'numeric':
            # 数值统计相似度
            similarities = []
            for key in ['mean', 'std', 'min', 'max', 'median']:
                if key in stats1 and key in stats2:
                    val1, val2 = stats1[key], stats2[key]
                    if val1 == val2 == 0:
                        similarities.append(1.0)
                    elif max(abs(val1), abs(val2)) == 0:
                        similarities.append(0.0)
                    else:
                        sim = 1 - abs(val1 - val2) / max(abs(val1), abs(val2))
                        similarities.append(max(0, sim))
            
            return np.mean(similarities) if similarities else 0.0
        
        elif stats1.get('type') == 'categorical':
            # 分类统计相似度
            unique_sim = 1 - abs(stats1.get('unique_count', 0) - stats2.get('unique_count', 0)) / max(
                stats1.get('unique_count', 1), stats2.get('unique_count', 1))
            
            # 最常见值的相似度
            common1 = set(stats1.get('most_common', {}).keys())
            common2 = set(stats2.get('most_common', {}).keys())
            common_sim = len(common1 & common2) / len(common1 | common2) if common1 | common2 else 0.0
            
            return (unique_sim + common_sim) / 2
        
        return 0.0

    def _align_columns_by_content(self, expect_df: pd.DataFrame, actual_df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, str]]:
        """Attempt to align dataframe columns by comparing their content."""
        if expect_df is None or actual_df is None:
            return actual_df.copy() if actual_df is not None else actual_df, {}

        if expect_df.empty or actual_df.empty:
            return actual_df.copy(), {}

        actual_df_aligned = actual_df.copy()
        actual_columns = list(actual_df.columns)
        mapping: Dict[str, str] = {}
        used_actual = set()

        for expect_col in expect_df.columns:
            best_col = None
            best_score = 0.0
            expect_series = expect_df[expect_col]
            for actual_col in actual_columns:
                if actual_col in used_actual:
                    continue
                actual_series = actual_df[actual_col]
                score = self._estimate_column_equivalence(expect_series, actual_series)
                if score > best_score:
                    best_score = score
                    best_col = actual_col

            if best_col is not None and best_score >= 0.9:
                if best_col != expect_col and expect_col not in actual_df_aligned.columns:
                    mapping[best_col] = expect_col
                used_actual.add(best_col)

        if mapping:
            actual_df_aligned = actual_df_aligned.rename(columns=mapping)

        return actual_df_aligned, mapping

    def _estimate_column_equivalence(self, expect_series: pd.Series, actual_series: pd.Series) -> float:
        """Estimate how similar two series are for the purpose of column alignment."""
        if expect_series is None or actual_series is None:
            return 0.0

        if not self._are_compatible_dtypes(str(expect_series.dtype), str(actual_series.dtype)):
            return 0.0

        expect_values = self._normalize_series_for_comparison(expect_series)
        actual_values = self._normalize_series_for_comparison(actual_series)

        if not expect_values and not actual_values:
            return 1.0

        if not expect_values or not actual_values:
            return 0.0

        expect_counter = Counter(expect_values)
        actual_counter = Counter(actual_values)
        overlap = sum(min(expect_counter[val], actual_counter.get(val, 0)) for val in expect_counter)
        total = max(sum(expect_counter.values()), sum(actual_counter.values()), 1)
        value_overlap = overlap / total

        if pd.api.types.is_numeric_dtype(expect_series) and pd.api.types.is_numeric_dtype(actual_series):
            expect_nonnull = expect_series.dropna()
            actual_nonnull = actual_series.dropna()
            if expect_nonnull.empty and actual_nonnull.empty:
                numeric_score = 1.0
            elif expect_nonnull.empty or actual_nonnull.empty:
                numeric_score = 0.0
            else:
                mean_diff = abs(float(expect_nonnull.mean()) - float(actual_nonnull.mean()))
                denom = max(abs(float(expect_nonnull.mean())),
                            abs(float(actual_nonnull.mean())),
                            float(expect_nonnull.std(ddof=0) or 0.0),
                            float(actual_nonnull.std(ddof=0) or 0.0),
                            1e-6)
                numeric_score = max(0.0, 1 - mean_diff / denom)
            similarity = value_overlap * 0.7 + numeric_score * 0.3
        else:
            similarity = value_overlap

        return float(np.clip(similarity, 0.0, 1.0))

    def _normalize_series_for_comparison(self, series: pd.Series, sample_size: int = 1000) -> List[str]:
        """Normalize a series into hashable string representations for comparison."""
        if series is None:
            return []

        non_null = series.dropna()
        if non_null.empty:
            return []

        if len(non_null) > sample_size:
            non_null = non_null.sample(sample_size, random_state=42, replace=False)

        normalized = []
        for value in non_null.tolist():
            normalized_value = self._normalize_value_for_hash(value)
            try:
                normalized.append(json.dumps(normalized_value, ensure_ascii=False, default=str))
            except TypeError:
                normalized.append(str(normalized_value))
        return normalized

    def _calculate_row_similarity(self, expect_df: pd.DataFrame, actual_df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate row-level overlap between two dataframes."""
        if expect_df.empty and actual_df.empty:
            return {'similarity': 1.0, 'overlap_ratio': 1.0, 'overlap_count': 0, 'expected_rows': 0, 'actual_rows': 0}

        if expect_df.empty or actual_df.empty:
            return {'similarity': 0.0, 'overlap_ratio': 0.0, 'overlap_count': 0,
                    'expected_rows': int(len(expect_df)), 'actual_rows': int(len(actual_df))}

        expect_counter = self._hash_dataframe_rows(expect_df)
        actual_counter = self._hash_dataframe_rows(actual_df)

        overlap = sum(min(expect_counter[key], actual_counter.get(key, 0)) for key in expect_counter)
        expected_total = sum(expect_counter.values())
        actual_total = sum(actual_counter.values())

        denominator = max(expected_total, actual_total, 1)
        union_denominator = expected_total + actual_total - overlap
        similarity = overlap / denominator
        overlap_ratio = overlap / union_denominator if union_denominator > 0 else 1.0

        return {
            'similarity': float(np.clip(similarity, 0.0, 1.0)),
            'overlap_ratio': float(np.clip(overlap_ratio, 0.0, 1.0)),
            'overlap_count': int(overlap),
            'expected_rows': int(expected_total),
            'actual_rows': int(actual_total)
        }

    def _hash_dataframe_rows(self, df: pd.DataFrame) -> Counter:
        """Hash each dataframe row to create an order-invariant signature."""
        hashed_rows = []
        for _, row in df.iterrows():
            normalized_values = [self._normalize_value_for_hash(value) for value in row.tolist()]
            signature = json.dumps(normalized_values, ensure_ascii=False, default=str)
            hashed_rows.append(hashlib.md5(signature.encode('utf-8')).hexdigest())
        return Counter(hashed_rows)

    def _normalize_value_for_hash(self, value: Any) -> Any:
        """Normalize heterogeneous values before hashing rows."""
        if pd.isna(value):
            return None

        if isinstance(value, (int, np.integer)):
            return int(value)

        if isinstance(value, (float, np.floating, Decimal)):
            return round(float(value), 6)

        if isinstance(value, (datetime.datetime, datetime.date)):
            return value.isoformat()

        if isinstance(value, (pd.Timestamp, np.datetime64)):
            return pd.to_datetime(value).isoformat()

        if isinstance(value, (list, tuple)):
            return [self._normalize_value_for_hash(v) for v in value]

        if isinstance(value, dict):
            return {str(k): self._normalize_value_for_hash(v) for k, v in sorted(value.items())}

        return str(value).strip()

    def _are_compatible_dtypes(self, dtype1: str, dtype2: str) -> bool:
        """检查数据类型是否兼容"""
        numeric_types = {'int', 'float', 'number'}
        text_types = {'object', 'string', 'category'}
        
        def get_type_category(dtype):
            dtype_lower = dtype.lower()
            if any(nt in dtype_lower for nt in numeric_types):
                return 'numeric'
            elif any(tt in dtype_lower for tt in text_types):
                return 'text'
            else:
                return 'other'
        
        return get_type_category(dtype1) == get_type_category(dtype2)
    
    def _calculate_size_similarity(self, expect_df: pd.DataFrame, actual_df: pd.DataFrame) -> float:
        """计算大小相似度"""
        expect_size = expect_df.shape[0] * expect_df.shape[1]
        actual_size = actual_df.shape[0] * actual_df.shape[1]
        
        if expect_size == 0 and actual_size == 0:
            return 1.0
        
        if expect_size == 0 or actual_size == 0:
            return 0.0
        
        return min(expect_size, actual_size) / max(expect_size, actual_size)
    
    def _zero_similarity_result(self) -> Dict[str, float]:
        """Return a zero similarity result profile."""
        return {
            'overall_similarity': 0.0,
            'structure_similarity': 0.0,
            'content_similarity': 0.0,
            'size_similarity': 0.0,
            'column_similarity': 0.0,
            'row_count_similarity': 0.0,
            'cosine_similarity': 0.0,
            'row_similarity': 0.0
        }

    def _perfect_similarity_result(self) -> Dict[str, float]:
        """Return a perfect similarity result profile."""
        return {
            'overall_similarity': 1.0,
            'structure_similarity': 1.0,
            'content_similarity': 1.0,
            'size_similarity': 1.0,
            'column_similarity': 1.0,
            'row_count_similarity': 1.0,
            'cosine_similarity': 1.0,
            'row_similarity': 1.0
        }

    def clear_cache(self):
        """清除缓存的向量化器和编码器"""
        self._vectorizers.clear()
        self._encoders.clear()
        self._scalers.clear()
        logger.info("相似度计算器缓存已清除")


def benchmark_similarity_methods(expect_df: pd.DataFrame, 
                               actual_df: pd.DataFrame,
                               iterations: int = 5) -> Dict[str, Any]:
    """
    基准测试不同相似度计算方法的性能
    
    Args:
        expect_df: 期望结果集
        actual_df: 实际结果集
        iterations: 测试迭代次数
        
    Returns:
        性能测试结果
    """
    import time
    
    # 优化方法
    optimized_calculator = OptimizedResultSetSimilarity()
    
    # 测试优化方法
    optimized_times = []
    for _ in range(iterations):
        start_time = time.time()
        optimized_result = optimized_calculator.calculate_similarity(expect_df, actual_df)
        optimized_times.append(time.time() - start_time)
    
    return {
        'optimized_method': {
            'avg_time': np.mean(optimized_times),
            'min_time': np.min(optimized_times),
            'max_time': np.max(optimized_times),
            'std_time': np.std(optimized_times),
            'result': optimized_result
        },
        'data_info': {
            'expect_shape': expect_df.shape,
            'actual_shape': actual_df.shape,
            'total_cells': expect_df.shape[0] * expect_df.shape[1] + actual_df.shape[0] * actual_df.shape[1]
        }
    }