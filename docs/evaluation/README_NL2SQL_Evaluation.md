# NL2SQL结果集相似度评估框架

## 🎯 项目概述

本项目实现了一个基于**Result-set Similarity**的NL2SQL评估框架，用于评估Text2SQL模型生成的SQL语句质量。该框架通过多维度相似度计算，提供全面的评估指标和可视化报告。

## 📊 评估指标

### 核心指标
- **结果集相似度 (Result-set Similarity)**: 比较期望SQL和实际SQL的执行结果
- **结构相似度 (Structure Similarity)**: 分析SQL语句的结构特征
- **内容相似度 (Content Similarity)**: 评估SQL语句的文本相似性
- **精确匹配率 (Exact Match)**: 计算完全匹配的SQL语句比例

### 评估维度
1. **列结构相似度**: 比较查询结果的列名和数量
2. **行数相似度**: 比较查询结果的行数
3. **内容相似度**: 比较具体的数据内容
4. **SQL复杂度**: 评估SQL语句的复杂程度

## 🏗️ 系统架构

```
NL2SQL评估框架/
├── 核心评估器/
│   ├── result_set_similarity_evaluator.py  # 完整版评估器（需数据库）
│   ├── mock_evaluation_demo.py             # 模拟版评估器（无需数据库）
│   └── config_evaluation.py                # 评估配置文件
├── 报告生成器/
│   ├── evaluation_report_generator.py      # HTML报告生成器
│   └── 报告模板和样式
├── Web界面集成/
│   ├── simple_web_server.py               # 集成评估API的Web服务器
│   └── text2sql_interface.html            # 包含评估功能的前端界面
└── 数据文件/
    ├── example/test.csv                    # 测试数据
    ├── mock_evaluation_report.json        # JSON格式评估报告
    └── nl2sql_evaluation_report.html      # HTML格式评估报告
```

## 🚀 快速开始

### 1. 环境准备
```bash
# 安装依赖
pip install pandas numpy pymysql

# 确保数据文件存在
ls example/test_old.csv
```

### 2. 运行模拟评估
```bash
# 运行模拟评估（推荐，无需数据库）
python mock_evaluation_demo.py
```

### 3. 生成HTML报告
```bash
# 生成可视化HTML报告
python evaluation_report_generator.py
```

### 4. 启动Web界面
```bash
# 启动集成评估功能的Web服务器
python simple_web_server.py
# 访问 http://localhost:5001
```

## 📈 评估结果示例

### 控制台输出
```
============================================================
🔍 NL2SQL结果集相似度评估报告 (模拟版本)
============================================================
📊 总记录数: 13
✅ 精确匹配: 6 条 (46.15%)
📈 平均结果集相似度: 0.9110
🏗️  平均结构相似度: 0.9269
📝 平均内容相似度: 0.9432
🔧 平均SQL复杂度: 4.92

📊 相似度分布:
   🟢 高相似度 (≥0.8): 11 条 (84.62%)
   🟡 中等相似度 (0.5-0.8): 1 条 (7.69%)
   🔴 低相似度 (<0.5): 1 条 (7.69%)
```

### JSON报告结构
```json
{
  "evaluation_summary": {
    "total_records": 13,
    "exact_match_rate": 0.4615,
    "average_result_set_similarity": 0.911,
    "average_structure_similarity": 0.9269,
    "similarity_distribution": {
      "high_similarity_count": 11,
      "high_similarity_rate": 0.8462
    }
  },
  "detailed_results": [...]
}
```

## 🎨 Web界面功能

### 评估功能
1. **评估CSV文件**: 一键评估整个数据集
2. **生成HTML报告**: 创建可视化评估报告
3. **查看报告**: 在浏览器中查看详细报告

### API接口
- `POST /api/evaluate-csv`: 评估CSV文件
- `POST /api/generate-html-report`: 生成HTML报告
- `GET /latest_evaluation_report.html`: 查看最新报告

## 🔧 配置说明

### 数据库配置 (config_evaluation.py)
```python
DATABASE_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': 'password',
    'database': 'test_db'
}
```

### 评估参数配置
```python
EVALUATION_CONFIG = {
    'similarity_weights': {
        'column_similarity': 0.3,
        'row_similarity': 0.3,
        'content_similarity': 0.4
    },
    'thresholds': {
        'high_similarity': 0.8,
        'medium_similarity': 0.5,
        'low_similarity': 0.2
    }
}
```

## 📋 数据格式要求

### 输入CSV格式
```csv
user_question,expect_sql,actual_sql
"用户问题","期望的SQL语句","实际生成的SQL语句"
```

### 示例数据
```csv
user_question,expect_sql,actual_sql
"测量点80184521最近三个月的用量数据","SELECT freeze_date, active_energy FROM table WHERE id = 80184521","SELECT freeze_date, collect_time, active_energy FROM table WHERE id = 80184521"
```

## 🎯 评估算法详解

### 1. 结果集相似度计算
```python
def calculate_result_set_similarity(expect_df, actual_df):
    # 列名相似度
    col_similarity = len(common_cols) / len(all_cols)
    
    # 行数相似度
    row_similarity = min(rows1, rows2) / max(rows1, rows2)
    
    # 内容相似度
    content_similarity = calculate_content_match(df1, df2)
    
    # 综合相似度
    overall = col_sim * 0.3 + row_sim * 0.3 + content_sim * 0.4
    return overall
```

### 2. 结构相似度计算
- SQL关键字匹配 (SELECT, FROM, WHERE, JOIN等)
- 表名和字段名相似度
- 函数和操作符使用情况

### 3. 复杂度评分
- 基础查询: 1.0分
- JOIN操作: 每个+2.0分
- 聚合函数: 每个+1.5分
- GROUP BY: +2.0分
- 子查询: 每个+1.0分

## 📊 报告功能

### HTML报告特性
- 📈 **交互式图表**: 相似度分布可视化
- 🔍 **详细分析**: 每条记录的详细对比
- 💡 **智能洞察**: 自动分析最佳/最差案例
- 📱 **响应式设计**: 支持移动端查看
- 🎨 **现代化UI**: 美观的界面设计

### 报告内容
1. **评估摘要**: 总体指标和统计信息
2. **相似度分布**: 高/中/低相似度分类
3. **详细结果**: 每条记录的完整评估信息
4. **洞察分析**: 质量评估和改进建议

## 🔄 使用流程

### 标准评估流程
1. **准备数据**: 确保CSV文件格式正确
2. **运行评估**: 使用模拟评估器或完整评估器
3. **生成报告**: 创建JSON和HTML格式报告
4. **分析结果**: 查看评估指标和详细分析
5. **优化改进**: 根据评估结果优化模型

### Web界面使用
1. 访问 http://localhost:5001
2. 点击"评估CSV文件"按钮
3. 查看评估结果摘要
4. 点击"生成HTML报告"
5. 点击"查看报告"打开详细报告

## 🛠️ 扩展功能

### 自定义评估器
```python
class CustomEvaluator(MockResultSetEvaluator):
    def custom_similarity_metric(self, sql1, sql2):
        # 实现自定义相似度算法
        pass
```

### 新增评估指标
- 语义相似度评估
- 执行效率对比
- 查询优化建议
- 错误类型分析

## 🚨 注意事项

1. **数据库连接**: 完整版评估器需要MySQL数据库连接
2. **数据安全**: 只支持SELECT语句执行，确保数据安全
3. **性能考虑**: 大数据集评估可能需要较长时间
4. **模拟评估**: 推荐使用模拟版本进行快速测试

## 📞 技术支持

### 常见问题
- **数据库连接失败**: 检查数据库配置和网络连接
- **CSV格式错误**: 确保列名正确且编码为UTF-8
- **评估结果异常**: 检查SQL语句格式和数据完整性

### 联系方式
- 项目地址: `e:\WorkSpace\text2sql\`
- 配置文件: `config_evaluation.py`
- 日志文件: `evaluation.log`

---

## 🎉 总结

本NL2SQL评估框架提供了全面的Text2SQL质量评估解决方案，支持多维度相似度计算、可视化报告生成和Web界面集成。通过Result-set Similarity算法，能够准确评估SQL生成质量，为模型优化提供数据支持。

**主要优势:**
- ✅ 多维度评估指标
- ✅ 可视化报告生成  
- ✅ Web界面集成
- ✅ 模拟评估支持
- ✅ 扩展性强
- ✅ 易于使用