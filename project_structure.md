# Text2SQL 项目工程化结构设计

## 新的目录结构

```
text2sql/
├── src/                          # 源代码目录
│   ├── text2sql/                 # 主包
│   │   ├── __init__.py
│   │   ├── core/                 # 核心模块
│   │   │   ├── __init__.py
│   │   │   ├── evaluation_framework.py    # 评估框架
│   │   │   ├── database_manager.py       # 数据库管理
│   │   │   └── api_client.py            # API客户端
│   │   ├── evaluators/           # 评估器模块
│   │   │   ├── __init__.py
│   │   │   ├── base_evaluator.py        # 基础评估器
│   │   │   ├── exact_match_evaluator.py
│   │   │   ├── execution_accuracy_evaluator.py
│   │   │   └── result_set_similarity_evaluator.py
│   │   ├── processors/           # 数据处理模块
│   │   │   ├── __init__.py
│   │   │   ├── csv_processor.py
│   │   │   └── json_converter.py
│   │   └── utils/               # 工具模块
│   │       ├── __init__.py
│   │       └── helpers.py
├── config/                      # 配置文件目录
│   ├── __init__.py
│   ├── database_config.py
│   ├── evaluation_config.py
│   └── api_config.py
├── scripts/                     # 脚本目录
│   ├── automation/              # 自动化脚本
│   │   ├── text2sql_automation.py
│   │   └── manager.cmd
│   ├── demo/                    # 演示脚本
│   │   ├── evaluation_demo.py
│   │   ├── mock_evaluation_demo.py
│   │   └── simple_demo.py
│   └── tools/                   # 工具脚本
│       ├── simple_converter.py
│       └── web_server.py
├── tests/                       # 测试目录
│   ├── __init__.py
│   ├── unit/                    # 单元测试
│   │   ├── test_evaluators.py
│   │   ├── test_processors.py
│   │   └── test_database.py
│   ├── integration/             # 集成测试
│   │   └── test_evaluation_flow.py
│   └── fixtures/                # 测试数据
│       ├── test.csv
│       ├── test.json
│       └── sample_data/
├── docs/                        # 文档目录
│   ├── README.md               # 主文档
│   ├── evaluation/             # 评估相关文档
│   │   ├── README_evaluation.md
│   │   ├── README_NL2SQL_Evaluation.md
│   │   └── 评估指标计算逻辑文档.md
│   ├── automation/             # 自动化文档
│   │   └── README_automation.md
│   ├── interface/              # 接口文档
│   │   └── README_interface.md
│   └── api/                    # API文档
├── sql/                        # SQL脚本目录
│   ├── create_evaluation_table.sql
│   └── create_evaluation_results_table.sql
├── web/                        # Web界面
│   ├── static/
│   ├── templates/
│   └── text2sql_interface.html
├── logs/                       # 日志目录
├── reports/                    # 报告输出目录
├── examples/                   # 示例数据
│   ├── question.csv
│   ├── test_clean.csv
│   └── sample_queries/
├── requirements.txt            # 依赖文件
├── setup.py                   # 安装配置
├── pyproject.toml            # 项目配置
├── .gitignore
└── README.md                 # 项目主文档
```

## 文件分类和移动计划

### 核心模块 (src/text2sql/core/)
- `nl2sql_evaluation_framework.py` → `src/text2sql/core/evaluation_framework.py`
- `database_manager.py` → `src/text2sql/core/database_manager.py`
- `api_client.py` → `src/text2sql/core/api_client.py`

### 评估器模块 (src/text2sql/evaluators/)
- `exact_match_evaluator.py` → `src/text2sql/evaluators/exact_match_evaluator.py`
- `execution_accuracy_evaluator.py` → `src/text2sql/evaluators/execution_accuracy_evaluator.py`
- `result_set_similarity_evaluator.py` → `src/text2sql/evaluators/result_set_similarity_evaluator.py`

### 数据处理模块 (src/text2sql/processors/)
- `csv_processor.py` → `src/text2sql/processors/csv_processor.py`
- `csv_to_json_converter.py` → `src/text2sql/processors/json_converter.py`

### 配置文件 (config/)
- `config.py` → `config/api_config.py`
- `config_evaluation.py` → `config/evaluation_config.py`

### 脚本文件 (scripts/)
- `text2sql_automation.py` → `scripts/automation/text2sql_automation.py`
- `evaluation_demo.py` → `scripts/demo/evaluation_demo.py`
- `mock_evaluation_demo.py` → `scripts/demo/mock_evaluation_demo.py`
- `simple_converter.py` → `scripts/tools/simple_converter.py`
- `web_server.py` → `scripts/tools/web_server.py`

### 测试文件 (tests/)
- `test_*.py` → `tests/unit/`
- `example/` → `tests/fixtures/`

### 文档文件 (docs/)
- 所有README文件 → `docs/`相应子目录

### SQL文件 (sql/)
- `create_*.sql` → `sql/`

### Web文件 (web/)
- `text2sql_interface.html` → `web/templates/`
- `simple_web_server.py` → `web/`

## 优势

1. **清晰的模块分离**：核心功能、评估器、处理器分别组织
2. **标准化结构**：符合Python项目最佳实践
3. **易于维护**：相关文件集中管理
4. **便于测试**：独立的测试目录结构
5. **文档组织**：按功能分类的文档结构
6. **配置管理**：统一的配置文件管理