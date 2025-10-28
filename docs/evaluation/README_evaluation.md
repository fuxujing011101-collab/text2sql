# NL2SQL评估框架使用指南

## 概述

NL2SQL评估框架是一个用于评估自然语言转SQL查询质量的综合工具。该框架支持多种评估指标，可以从数据库读取评估记录，并将评估结果存储到数据库中进行持久化管理。

## 主要功能

### 1. 多维度评估
- **精确匹配评估**: 比较生成的SQL与期望SQL的字符串相似度
- **执行准确性评估**: 比较SQL执行结果的一致性
- **结果相似度评估**: 评估查询结果的语义相似性

### 2. 数据库集成
- 从数据库读取待评估记录
- 将评估结果存储到数据库
- 支持批次管理和结果查询
- 提供统计汇总功能

### 3. 灵活配置
- 支持自定义评估器
- 可配置数据库连接
- 支持批量处理和增量评估

## 数据库表结构

### 评估结果表 (`nl2sql_evaluation_results`)
存储详细的评估结果，包括各项评估分数和详细信息。

### 批次汇总表 (`nl2sql_evaluation_batch_summary`)
存储评估批次的统计信息，包括平均分数、最高分数等。

### 评估器配置表 (`nl2sql_evaluator_configs`)
存储评估器的配置信息。

## 使用方法

### 1. 基本使用

```python
from nl2sql_evaluation_framework import NL2SQLEvaluationFramework
from exact_match_evaluator import ExactMatchEvaluator
from execution_accuracy_evaluator import ExecutionAccuracyEvaluator
from database_manager import DatabaseManager

# 创建评估器
evaluators = {
    'Exact Match': ExactMatchEvaluator(case_sensitive=False),
    'Execution Accuracy': ExecutionAccuracyEvaluator(db_config=db_config)
}

# 创建数据库管理器
db_manager = DatabaseManager(db_config)

# 创建评估框架
framework = NL2SQLEvaluationFramework(
    evaluators=evaluators,
    db_manager=db_manager
)

# 准备评估数据
data = [
    {
        "id": "001",
        "question": "查询所有用户",
        "expected_sql": "SELECT * FROM users;",
        "actual_sql": "SELECT * FROM users;",
        "generated_sql": "SELECT * FROM users;"
    }
]

# 执行评估
results = framework.evaluate_dataset(
    data,
    batch_name="测试批次",
    save_to_db=True
)
```

### 2. 从数据库加载数据

```python
# 从数据库加载待评估记录
data = framework.load_data_from_database(
    limit=100,
    status_filter='pending'
)

# 对加载的数据进行评估
results = framework.evaluate_dataset(
    data,
    batch_name="数据库批次",
    save_to_db=True
)
```

### 3. 查询评估结果

```python
# 查询最佳评估结果
top_results = framework.query_evaluation_results(
    limit=10,
    min_score=0.8
)

# 查询特定批次的结果
batch_results = framework.query_evaluation_results(
    batch_id="specific_batch_id"
)

# 获取批次汇总信息
summaries = framework.get_batch_summary(limit=5)
```

## 配置说明

### 数据库配置

```python
db_config = {
    'host': 'localhost',
    'port': 3306,
    'user': 'username',
    'password': 'password',
    'database': 'text2sql_evaluation',
    'charset': 'utf8mb4'
}
```

### 评估器配置

#### 精确匹配评估器
```python
exact_match_evaluator = ExactMatchEvaluator(
    case_sensitive=False,      # 是否区分大小写
    normalize_whitespace=True  # 是否标准化空白字符
)
```

#### 执行准确性评估器
```python
execution_evaluator = ExecutionAccuracyEvaluator(
    db_config=db_config,       # 数据库配置
    timeout=30                 # 查询超时时间（秒）
)
```

## 运行演示

使用提供的演示脚本来测试完整的评估流程：

```bash
python evaluation_demo.py
```

演示脚本包含以下功能：
1. 使用示例数据进行评估
2. 演示数据库操作功能
3. 演示从数据库加载数据进行评估

## 日志和输出

### 日志配置
框架使用Python标准日志模块，支持文件和控制台输出。日志级别可以通过配置调整。

### 结果输出
评估结果可以：
- 保存为JSON文件
- 存储到数据库
- 在控制台显示汇总信息

## 扩展开发

### 自定义评估器

创建自定义评估器需要继承基础评估器类并实现`evaluate`方法：

```python
class CustomEvaluator:
    def __init__(self, **kwargs):
        # 初始化配置
        pass
    
    def evaluate(self, expected_sql: str, actual_sql: str, **kwargs) -> Dict[str, Any]:
        # 实现评估逻辑
        return {
            'score': score,
            'details': details
        }
```

### 数据源扩展

可以扩展`load_data_from_database`方法以支持不同的数据源格式和查询条件。

## 注意事项

1. **数据库权限**: 确保数据库用户具有创建表、插入、更新和查询的权限
2. **性能考虑**: 大批量评估时建议分批处理，避免内存溢出
3. **错误处理**: 框架提供了完善的错误处理机制，但仍需注意SQL语法错误等异常情况
4. **数据安全**: 评估过程中可能涉及敏感数据，请确保数据库连接的安全性

## 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查数据库配置信息
   - 确认数据库服务是否运行
   - 验证用户权限

2. **评估器初始化失败**
   - 检查依赖库是否安装
   - 验证配置参数是否正确

3. **SQL执行错误**
   - 检查SQL语法是否正确
   - 确认数据库表结构是否存在

### 调试建议

1. 启用详细日志输出
2. 使用小批量数据进行测试
3. 检查数据库表结构和索引
4. 验证评估器配置参数

## 更新日志

- v1.0: 初始版本，支持基本评估功能
- v1.1: 添加数据库集成功能
- v1.2: 增加批次管理和结果查询功能