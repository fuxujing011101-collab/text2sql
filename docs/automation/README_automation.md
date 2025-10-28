# Text2SQL自动化评估脚本

这是一个完整的自动化脚本，用于处理CSV文件中的问题，调用Text2SQL API生成SQL，并将结果存储到PostgreSQL数据库中。

## 功能特性

- 📁 **CSV文件处理**: 自动读取和解析test.csv文件
- 🌐 **API调用**: 调用Text2SQL API生成SQL语句
- 🗄️ **数据库存储**: 将评估结果存储到PostgreSQL数据库
- 📊 **批处理**: 支持分批处理，避免API过载
- 📝 **日志记录**: 详细的日志记录和进度跟踪
- 📈 **统计报告**: 完整的执行统计和成功率报告

## 文件结构

```
text2sql/
├── text2sql_automation.py      # 主自动化脚本
├── csv_processor.py            # CSV文件处理模块
├── api_client.py              # API调用模块
├── database_manager.py        # 数据库管理模块
├── create_evaluation_table.sql # 数据库表结构
├── requirements_automation.txt # Python依赖
├── run_automation.cmd         # Windows运行脚本
└── README_automation.md       # 说明文档
```

## 数据库表结构

脚本会自动创建 `text2sql_evaluation_records` 表，包含以下字段：

- `id`: 主键ID
- `user_question`: 用户问题
- `expect_sql`: 期望的SQL
- `actual_sql`: 实际的SQL
- `generated_sql`: API生成的SQL
- `api_response`: API完整响应（JSON格式）
- `evaluation_status`: 评估状态（pending/success/failed）
- `created_at`: 创建时间
- `updated_at`: 更新时间
- `error_message`: 错误信息
- `processing_time_ms`: 处理时间（毫秒）

## 快速开始

### 方法1: 使用批处理文件（推荐）

1. 双击运行 `run_automation.cmd`
2. 脚本会自动安装依赖并开始处理

### 方法2: 手动运行

1. **安装依赖**:
   ```bash
   pip install -r requirements_automation.txt
   ```

2. **运行脚本**:
   ```bash
   python text2sql_automation.py
   ```

## 配置选项

### 命令行参数

```bash
python text2sql_automation.py [选项]
```

可用选项：

- `--csv`: CSV文件路径（默认: `e:\WorkSpace\text2sql\example\test.csv`）
- `--api-url`: Text2SQL API地址（默认: `http://10.32.155.115:8002/api/text2sql/generate`）
- `--batch-size`: 批处理大小（默认: 5）
- `--delay`: API调用间隔时间，秒（默认: 0.5）
- `--log-level`: 日志级别（DEBUG/INFO/WARNING/ERROR，默认: INFO）

### 示例用法

```bash
# 使用自定义参数运行
python text2sql_automation.py --csv "path/to/your/test.csv" --batch-size 3 --delay 1.0

# 启用调试日志
python text2sql_automation.py --log-level DEBUG

# 使用不同的API地址
python text2sql_automation.py --api-url "http://your-api-server:port/api/text2sql/generate"
```

## 环境配置

### 数据库配置

脚本使用以下环境变量配置PostgreSQL连接（如果未设置则使用默认值）：

```bash
POSTGRES_HOST=10.32.233.18      # 数据库主机
POSTGRES_PORT=15432             # 数据库端口
POSTGRES_USER=pgvector          # 数据库用户名
POSTGRES_PASSWORD=pgvector      # 数据库密码
POSTGRES_DATABASE=agent_dev     # 数据库名称
```

### API配置

- **API地址**: `http://10.32.155.115:8002/api/text2sql/generate`
- **请求格式**: JSON `{"userQuestion": "问题内容"}`
- **响应格式**: JSON `{"data": {"sql": "生成的SQL"}}`

## 日志和监控

### 日志文件

- **文件名**: `text2sql_automation.log`
- **格式**: `时间戳 - 日志级别 - 消息内容`
- **编码**: UTF-8

### 执行统计

脚本完成后会显示详细的执行统计：

```
执行摘要
============================================================
总记录数: 33
已处理记录数: 33
API调用成功: 30
API调用失败: 3
数据库插入成功: 33
数据库插入失败: 0
总耗时: 45.67秒
API成功率: 90.9%
数据库成功率: 100.0%
平均每条记录处理时间: 1.38秒
============================================================
```

## 错误处理

脚本包含完善的错误处理机制：

1. **CSV文件验证**: 检查文件存在性和格式正确性
2. **API调用重试**: 自动处理网络错误和超时
3. **数据库连接**: 自动重连和事务管理
4. **数据验证**: 验证必需字段和数据格式

## 性能优化

- **批处理**: 避免单条记录处理的开销
- **延迟控制**: 防止API服务器过载
- **连接复用**: 复用数据库连接
- **内存管理**: 分批处理大文件

## 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查数据库服务是否运行
   - 验证连接参数是否正确
   - 确认网络连通性

2. **API调用失败**
   - 检查API服务是否可用
   - 验证API地址是否正确
   - 检查网络连接

3. **CSV文件读取失败**
   - 确认文件路径正确
   - 检查文件编码（应为UTF-8）
   - 验证CSV格式是否正确

### 调试技巧

1. **启用调试日志**:
   ```bash
   python text2sql_automation.py --log-level DEBUG
   ```

2. **减少批处理大小**:
   ```bash
   python text2sql_automation.py --batch-size 1
   ```

3. **增加延迟时间**:
   ```bash
   python text2sql_automation.py --delay 2.0
   ```

## 扩展功能

脚本设计为模块化，可以轻松扩展：

- 添加新的数据源处理器
- 集成其他API服务
- 实现不同的存储后端
- 添加评估指标计算

## 许可证

本项目遵循MIT许可证。