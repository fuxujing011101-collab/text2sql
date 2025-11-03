# Text2SQL 评估框架

一个专业的Text2SQL模型评估框架，支持多种评估指标和自动化评估流程。

## 🚀 快速开始

### 安装

```bash
# 克隆项目
git clone <repository-url>
cd text2sql

# 安装依赖
pip install -r requirements.txt

# 或使用pip安装（如果已发布到PyPI）
pip install text2sql-evaluator
```

### 基本使用

#### 1. 命令行工具

```bash
# 初始化项目
python -m src.text2sql.cli init

# 运行评估
python -m src.text2sql.cli evaluate -i examples/test_old.csv -o reports/

# 启动Web服务器
python -m src.text2sql.cli web --port 5000

# 查看帮助
python -m src.text2sql.cli --help
```

#### 2. Python API

```python
from src.text2sql.core.evaluation_framework import NL2SQLEvaluationFramework
from src.text2sql.evaluators.exact_match_evaluator import ExactMatchEvaluator
from src.text2sql.evaluators.execution_accuracy_evaluator import ExecutionAccuracyEvaluator

# 创建评估器
evaluators = [
    ExactMatchEvaluator(),
    ExecutionAccuracyEvaluator()
]

# 创建评估框架
framework = NL2SQLEvaluationFramework(evaluators=evaluators)

# 运行评估
results = framework.evaluate_batch(data, batch_name="test_batch")
```

## 📁 项目结构

```
text2sql/
├── src/text2sql/           # 核心源代码
│   ├── core/              # 核心模块
│   │   ├── evaluation_framework.py
│   │   ├── database_manager.py
│   │   └── api_client.py
│   ├── evaluators/        # 评估器
│   │   ├── exact_match_evaluator.py
│   │   └── execution_accuracy_evaluator.py
│   ├── processors/        # 数据处理器
│   │   └── csv_processor.py
│   ├── utils/            # 工具函数
│   │   └── helpers.py
│   └── cli.py            # 命令行接口
├── config/               # 配置文件
│   ├── api_config.py
│   ├── database_config.py
│   └── evaluation_config.py
├── scripts/              # 脚本工具
│   ├── demo/            # 演示脚本
│   ├── automation/      # 自动化脚本
│   └── tools/           # 工具脚本
├── tests/               # 测试文件
│   ├── unit/           # 单元测试
│   └── integration/    # 集成测试
├── docs/                # 文档
│   ├── api/            # API文档
│   ├── evaluation/     # 评估相关文档
│   ├── automation/     # 自动化文档
│   └── interface/      # 界面文档
├── examples/            # 示例数据
├── logs/               # 日志文件
├── reports/            # 评估报告
└── web/                # Web界面
    ├── static/         # 静态资源
    └── templates/      # 模板文件
```

## 🔧 配置

### 数据库配置

编辑 `config/database_config.py`:

```python
DATABASE_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'text2sql_db',
    'user': 'username',
    'password': 'password'
}
```

### API配置

编辑 `config/api_config.py`:

```python
API_CONFIG = {
    'url': 'http://your-text2sql-api.com/generate',
    'headers': {
        'Authorization': 'Bearer your-token'
    }
}
```

## 📊 评估指标

### 1. 精确匹配 (Exact Match)
- 比较生成SQL与标准SQL的字符串相似度
- 支持SQL标准化和格式化

### 2. 执行准确性 (Execution Accuracy)
- 在真实数据库上执行SQL并比较结果
- 支持结果集比较和错误处理

## 🌐 Web界面

启动Web服务器后，访问 `http://localhost:5000` 使用图形界面：

- 实时SQL生成和评估
- 批量数据处理
- 评估结果可视化
- 历史记录管理

## 🔄 自动化评估

使用自动化脚本进行批量评估：

```bash
python scripts/automation/text2sql_automation.py --input examples/test_old.csv --output reports/
```

## 📈 报告生成

评估完成后会生成多种格式的报告：

- JSON格式：详细的评估数据
- HTML格式：可视化报告
- TXT格式：简要统计信息

## 🧪 测试

```bash
# 运行所有测试
pytest tests/

# 运行单元测试
pytest tests/unit/

# 运行集成测试
pytest tests/integration/
```

## 📚 文档

- [评估框架文档](docs/evaluation/README_evaluation.md)
- [自动化文档](docs/automation/README_automation.md)
- [Web界面文档](docs/interface/README_interface.md)
- [API文档](docs/api/)

## 🤝 贡献

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🆘 支持

如果遇到问题或需要帮助：

1. 查看 [文档](docs/)
2. 搜索 [Issues](../../issues)
3. 创建新的 [Issue](../../issues/new)

## 🔄 更新日志

### v1.0.0
- 初始版本发布
- 支持精确匹配和执行准确性评估
- 提供Web界面和命令行工具
- 完整的项目工程化结构
