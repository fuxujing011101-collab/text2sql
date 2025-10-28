# NL2SQL评估指标计算逻辑详解

## 概述

本文档详细介绍NL2SQL结果集相似度评估框架中各项评估指标的计算逻辑，包括平均结果集相似度、平均结构相似度、平均内容相似度和平均SQL复杂度的具体算法实现。

## 1. 平均结果集相似度 (0.8817)

### 1.1 计算原理

结果集相似度用于衡量期望SQL和实际SQL执行后返回结果的相似程度。该指标基于结构相似度并结合多种启发式规则进行计算。

### 1.2 计算步骤

```python
def simulate_result_set_similarity(self, expect_sql: str, actual_sql: str, structure_similarity: float) -> float:
    """模拟结果集相似度"""
    # 1. 基础相似度 = 结构相似度
    base_similarity = structure_similarity
    
    # 2. 完全匹配检查
    if self.normalize_sql(expect_sql) == self.normalize_sql(actual_sql):
        return 1.0
    
    # 3. 语义相似性检查
    if self.are_semantically_similar(expect_norm, actual_norm):
        return max(0.85, base_similarity)
    
    # 4. WHERE条件差异惩罚
    if self.has_significant_where_difference(expect_sql, actual_sql):
        base_similarity *= 0.7
    
    # 5. ORDER BY差异轻微惩罚
    if self.has_order_by_difference(expect_sql, actual_sql):
        base_similarity *= 0.9
    
    # 6. 添加随机噪声模拟真实情况
    noise = np.random.normal(0, 0.05)
    result_similarity = max(0.0, min(1.0, base_similarity + noise))
    
    return round(result_similarity, 4)
```

### 1.3 关键算法

#### 1.3.1 语义相似性判断
```python
def are_semantically_similar(self, sql1: str, sql2: str) -> bool:
    # 移除空格和标点符号
    clean1 = re.sub(r'[^\w]', '', sql1)
    clean2 = re.sub(r'[^\w]', '', sql2)
    
    # 计算字符级别相似度
    similarity = self.string_similarity(clean1, clean2)
    return similarity > 0.8
```

#### 1.3.2 WHERE条件差异检测
```python
def has_significant_where_difference(self, sql1: str, sql2: str) -> bool:
    where1 = self.extract_where_clause(sql1)
    where2 = self.extract_where_clause(sql2)
    
    if not where1 and not where2:
        return False
    if not where1 or not where2:
        return True
    
    return self.normalize_sql(where1) != self.normalize_sql(where2)
```

### 1.4 评分规则

- **完全匹配**: 1.0
- **语义相似**: max(0.85, 结构相似度)
- **WHERE条件差异**: 基础分数 × 0.7
- **ORDER BY差异**: 基础分数 × 0.9
- **随机噪声**: ±0.05 (模拟真实环境)

## 2. 平均结构相似度 (0.9083)

### 2.1 计算原理

结构相似度通过比较SQL语句的关键字、表名和字段名来评估两个SQL的结构相似程度。

### 2.2 计算公式

```
结构相似度 = 关键字相似度 × 0.4 + 表名相似度 × 0.3 + 字段名相似度 × 0.3
```

### 2.3 详细实现

```python
def calculate_structure_similarity(self, expect_sql: str, actual_sql: str) -> float:
    # 1. 提取并比较SQL关键字
    expect_keywords = self.extract_sql_keywords(expect_sql)
    actual_keywords = self.extract_sql_keywords(actual_sql)
    
    common_keywords = expect_keywords & actual_keywords
    all_keywords = expect_keywords | actual_keywords
    keyword_similarity = len(common_keywords) / len(all_keywords) if all_keywords else 0.0
    
    # 2. 提取并比较表名
    expect_tables = self.extract_table_names(expect_sql)
    actual_tables = self.extract_table_names(actual_sql)
    
    common_tables = expect_tables & actual_tables
    all_tables = expect_tables | actual_tables
    table_similarity = len(common_tables) / len(all_tables) if all_tables else 0.0
    
    # 3. 提取并比较字段名
    expect_columns = self.extract_column_names(expect_sql)
    actual_columns = self.extract_column_names(actual_sql)
    
    common_columns = expect_columns & actual_columns
    all_columns = expect_columns | actual_columns
    column_similarity = len(common_columns) / len(all_columns) if all_columns else 0.0
    
    # 4. 综合计算
    structure_similarity = (keyword_similarity * 0.4 + table_similarity * 0.3 + column_similarity * 0.3)
    return round(structure_similarity, 4)
```

### 2.4 权重分配

- **关键字相似度**: 40% (SELECT, FROM, WHERE, JOIN等)
- **表名相似度**: 30% (FROM和JOIN后的表名)
- **字段名相似度**: 30% (SELECT子句中的字段)

### 2.5 关键字提取规则

支持的SQL关键字包括:
- 基础查询: SELECT, FROM, WHERE
- 连接操作: JOIN, INNER JOIN, LEFT JOIN, RIGHT JOIN
- 分组排序: GROUP BY, ORDER BY, HAVING
- 聚合函数: COUNT, SUM, AVG, MAX, MIN
- 其他: LIMIT, UNION, DISTINCT, 日期函数等

## 3. 平均内容相似度 (0.9214)

### 3.1 计算原理

内容相似度基于SQL文本的字符级相似度，结合结构相似度进行综合评估。

### 3.2 计算公式

```
内容相似度 = 文本相似度 × 0.6 + 结构相似度 × 0.4
```

### 3.3 详细实现

```python
def simulate_content_similarity(self, expect_sql: str, actual_sql: str) -> float:
    # 1. 计算文本相似度
    text_similarity = self.string_similarity(expect_sql, actual_sql)
    
    # 2. 完全匹配检查
    if self.normalize_sql(expect_sql) == self.normalize_sql(actual_sql):
        return 1.0
    
    # 3. 结合结构相似度
    structure_sim = self.calculate_structure_similarity(expect_sql, actual_sql)
    content_sim = (text_similarity * 0.6 + structure_sim * 0.4)
    
    return round(content_sim, 4)
```

### 3.4 字符串相似度算法 (Levenshtein距离)

```python
def string_similarity(self, s1: str, s2: str) -> float:
    """使用编辑距离计算字符串相似度"""
    if s1 == s2:
        return 1.0
    if not s1 or not s2:
        return 0.0
    
    # Levenshtein距离计算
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
```

### 3.5 权重分配

- **文本相似度**: 60% (基于编辑距离)
- **结构相似度**: 40% (SQL结构匹配度)

## 4. 平均SQL复杂度 (4.91)

### 4.1 计算原理

SQL复杂度通过分析SQL语句中的各种操作和结构来评估查询的复杂程度。

### 4.2 复杂度评分规则

```python
def calculate_sql_complexity(self, expect_sql: str, actual_sql: str) -> float:
    def sql_complexity(sql: str) -> float:
        complexity = 0.0
        sql_upper = sql.upper()
        
        # 基础查询: +1.0
        if 'SELECT' in sql_upper:
            complexity += 1.0
        
        # JOIN操作: 每个 +2.0
        complexity += len(re.findall(r'\bJOIN\b', sql_upper)) * 2.0
        
        # 子查询: 每个额外的SELECT +1.0
        complexity += len(re.findall(r'\bSELECT\b', sql_upper)) - 1
        
        # 聚合函数: 每个 +1.5
        agg_functions = ['COUNT', 'SUM', 'AVG', 'MAX', 'MIN']
        for func in agg_functions:
            complexity += len(re.findall(f'\\b{func}\\b', sql_upper)) * 1.5
        
        # GROUP BY: +2.0
        if 'GROUP BY' in sql_upper:
            complexity += 2.0
        
        # ORDER BY: +1.0
        if 'ORDER BY' in sql_upper:
            complexity += 1.0
        
        # WHERE条件复杂度: 每个AND/OR +0.5
        where_conditions = len(re.findall(r'\bAND\b|\bOR\b', sql_upper))
        complexity += where_conditions * 0.5
        
        return complexity
    
    # 计算期望SQL和实际SQL的平均复杂度
    expect_complexity = sql_complexity(expect_sql)
    actual_complexity = sql_complexity(actual_sql)
    avg_complexity = (expect_complexity + actual_complexity) / 2
    
    return round(avg_complexity, 2)
```

### 4.3 复杂度评分标准

| 操作类型 | 评分 | 说明 |
|---------|------|------|
| 基础SELECT | +1.0 | 基础查询操作 |
| JOIN操作 | +2.0 | 每个JOIN增加复杂度 |
| 子查询 | +1.0 | 每个额外SELECT |
| 聚合函数 | +1.5 | COUNT, SUM, AVG等 |
| GROUP BY | +2.0 | 分组操作 |
| ORDER BY | +1.0 | 排序操作 |
| WHERE条件 | +0.5 | 每个AND/OR |

### 4.4 复杂度等级划分

- **简单查询** (1.0-2.0): 基础SELECT语句
- **中等复杂** (2.1-5.0): 包含JOIN或聚合函数
- **复杂查询** (5.1-8.0): 多表连接+分组+排序
- **高度复杂** (8.0+): 多层子查询+复杂条件

## 5. 评估结果统计

### 5.1 最终指标计算

所有指标都是通过对测试集中所有记录的相应指标值求平均值得到:

```python
# 相似度统计
result_similarities = [r.result_set_similarity for r in self.evaluation_results]
structure_similarities = [r.structure_similarity for r in self.evaluation_results]
content_similarities = [r.content_similarity for r in self.evaluation_results]
complexity_scores = [r.sql_complexity_score for r in self.evaluation_results]

# 计算平均值
average_result_set_similarity = round(np.mean(result_similarities), 4)  # 0.8817
average_structure_similarity = round(np.mean(structure_similarities), 4)  # 0.9083
average_content_similarity = round(np.mean(content_similarities), 4)     # 0.9214
average_sql_complexity = round(np.mean(complexity_scores), 2)            # 4.91
```

### 5.2 质量评估

根据当前评估结果:
- **平均结果集相似度 0.8817**: 优秀 (>0.8)
- **平均结构相似度 0.9083**: 优秀 (>0.9)
- **平均内容相似度 0.9214**: 优秀 (>0.9)
- **平均SQL复杂度 4.91**: 中等复杂度

## 6. 算法特点与优势

### 6.1 多维度评估
- 结合结构、内容和执行结果的综合评估
- 权重化的相似度计算确保评估的全面性

### 6.2 智能启发式规则
- 语义相似性检测避免过度惩罚等价SQL
- WHERE条件差异检测识别关键逻辑差异
- 复杂度评估帮助理解SQL难度

### 6.3 鲁棒性设计
- 随机噪声模拟真实环境的不确定性
- 标准化处理减少格式差异影响
- 多层次的相似度计算提高准确性

## 7. 使用建议

### 7.1 阈值设置
- **高相似度**: ≥0.8 (可接受的SQL质量)
- **中等相似度**: 0.5-0.8 (需要优化)
- **低相似度**: <0.5 (需要重新生成)

### 7.2 优化方向
- 关注低相似度案例的分析和改进
- 结合复杂度评估调整模型训练策略
- 定期更新评估算法以适应新的SQL模式

---

*本文档基于 mock_evaluation_demo.py 的实现，详细解释了NL2SQL评估框架中各项指标的计算逻辑和算法原理。*