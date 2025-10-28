<<<<<<< HEAD
# text2sql

text2sql
=======
# Text2SQL 验证集评估系统

这是一个用于评估Text2SQL模型性能的综合评估系统，支持精确匹配(Exact Match, EM)和执行准确性(Execution Accuracy, EX)两种评估方式。

## 功能特性

- **精确匹配(EM)评估**: 比较模型生成的SQL查询与标准答案是否完全一致
- **执行准确性(EX)评估**: 运行SQL查询并比较执行结果是否一致
- **批量评估**: 支持从CSV文件批量加载测试数据进行评估
- **详细报告**: 生成JSON和文本格式的详细评估报告
- **错误分析**: 提供详细的错误分析和不匹配信息

## 安装依赖

```bash
pip install -r requirements.txt
```

## 配置说明

### 数据库配置
在 `config.py` 中配置数据库连接信息：

```python
DATABASE_CONFIG = {
    'host': '10.32.233.90',
    'port': 32202,
    'database': 'dw',
    'username': 'root',
    'password': 'Kaifa@123',
    'charset': 'utf8mb4',
    'use_unicode': True,
    'autocommit': True
}
```

### 测试数据格式
CSV文件需要包含以下列：
- `user_question`: 用户问题
- `expect_sql`: 期望的SQL查询
- `actual_sql`: 模型生成的SQL查询

示例：
```csv
user_question,expect_sql,actual_sql
测量点80184521最近三个月日结正向有功用量数据是多少,"SELECT freeze_date, active_energy_import_interval AS active_energy_import_daily FROM dwd_fact_daily WHERE meter_pnt_id = 80184521 AND freeze_date >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH) ORDER BY freeze_date DESC","SELECT freeze_date, collect_time, active_energy_import_interval AS active_energy_import_daily FROM dwd_fact_daily WHERE meter_pnt_id = 80184521 AND freeze_date >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH) ORDER BY collect_time DESC"
```

## 使用方法

### 1. 直接运行主脚本
```bash
python text2sql_evaluator.py
```

### 2. 编程方式使用
```python
from text2sql_evaluator import Text2SQLEvaluator

# 创建评估器
evaluator = Text2SQLEvaluator()

# 执行批量评估
results = evaluator.evaluate_batch('example/test.csv')

# 生成报告
report_files = evaluator.generate_report(results)
```

### 3. 单个样本评估
```python
from text2sql_evaluator import Text2SQLEvaluator

evaluator = Text2SQLEvaluator()

# 评估单个样本
result = evaluator.evaluate_single(
    predicted_sql="SELECT * FROM table WHERE id = 1",
    expected_sql="SELECT * FROM table WHERE id = 1",
    question="查询ID为1的记录"
)

print(f"精确匹配: {result['exact_match']}")
print(f"执行准确性: {result['execution_accuracy']['execution_match']}")
```

## 评估指标说明

### 精确匹配(EM)
- 比较SQL语句的字符串是否完全一致
- 支持SQL标准化（空白字符处理、关键字大小写统一等）
- 严格的评估方式，适用于验证集

### 执行准确性(EX)
- 实际执行SQL查询并比较结果
- 更宽松的评估方式，允许语法差异但结果正确
- 支持查询结果的标准化比较

### 综合评估
- 同时提供EM和EX的准确率
- 计算同时满足两种评估的样本比例
- 提供详细的错误分析

## 输出文件

- `evaluation_report.json`: JSON格式的详细评估结果
- `detailed_evaluation_report.txt`: 文本格式的详细报告
- 控制台输出: 评估摘要信息

## 注意事项

1. 确保数据库连接配置正确
2. 测试数据CSV文件格式符合要求
3. SQL查询执行有超时限制（默认30秒）
4. 查询结果有行数限制（默认1000行）
5. 建议在测试环境中运行，避免对生产数据库造成影响

## 错误处理

系统会捕获并记录以下类型的错误：
- 数据库连接错误
- SQL语法错误
- 查询执行超时
- 数据格式错误

所有错误信息都会包含在评估报告中，便于问题诊断和修复。
>>>>>>> a468090 ([text2sql] 项目初始化init)
