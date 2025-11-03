# Text2SQL 可视化界面使用说明

## 🎯 功能概述

这是一个完整的Text2SQL可视化界面，支持：
- 输入自然语言问题，调用API生成SQL
- 手动编辑和修改生成的SQL
- SQL执行预览（需要数据库配置）
- 保存记录到CSV文件
- 操作历史记录

## 🚀 快速开始

### 1. 启动服务器

```bash
# 方式1：使用简化版服务器（推荐）
python simple_web_server.py

# 方式2：使用Flask服务器（需要安装Flask）
pip install flask flask-cors
python web_server.py
```

### 2. 访问界面

打开浏览器访问：`http://localhost:5000`

## 📋 界面功能

### 问题输入区域
- 输入自然语言问题
- 点击"生成SQL"调用Text2SQL API
- 显示生成进度

### 生成SQL区域 (actual_sql)
- 显示API生成的原始SQL
- 支持手动编辑
- 可执行预览（需要数据库连接）
- 可复制到期望SQL区域

### 期望SQL区域 (expect_sql)
- 手动编辑确认后的SQL
- 支持执行预览
- 最终保存的SQL版本

### 数据库连接
- 测试数据库连接状态
- 执行SQL预览功能

### 保存功能
- 将问题、生成SQL、期望SQL保存到CSV文件
- 自动追加到 `example/test.csv`
- 保存后清空表单

## ⚙️ 配置说明

### API配置
在 `simple_web_server.py` 中修改：
```python
TEXT2SQL_API = {
    'url': 'http://10.32.233.31:32210/api/text2sql/generate',
    'headers': {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer fixed_access_token_123456'
    }
}
```

### 数据库配置
如需SQL执行预览功能，在 `config.py` 中配置：
```python
DATABASE_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': 'password',
    'database': 'test_db'
}
```

### CSV文件配置
保存路径在 `config.py` 中设置：
```python
EVALUATION_CONFIG = {
    'csv_file_path': 'example/test_old.csv'
}
```

## 📁 文件结构

```
text2sql/
├── text2sql_interface.html      # 前端界面
├── simple_web_server.py         # 简化版后端服务器
├── web_server.py                # Flask版后端服务器
├── config.py                    # 配置文件
├── example/
│   └── test.csv                 # 保存的测试数据
└── README_interface.md          # 本说明文档
```

## 🔧 API接口

### POST /api/generate-sql
生成SQL接口
```json
{
    "userQuestion": "测量点80184521最近三个月日结正向有功用量有多少天是0用量"
}
```

### POST /api/save-record
保存记录接口
```json
{
    "user_question": "问题内容",
    "actual_sql": "生成的SQL",
    "expect_sql": "期望的SQL"
}
```

### POST /api/execute-sql
执行SQL接口（需要数据库配置）
```json
{
    "sql": "SELECT * FROM table"
}
```

## 🎨 界面特性

- **响应式设计**：支持桌面和移动设备
- **现代化UI**：渐变背景、卡片式布局
- **实时反馈**：加载状态、成功/错误提示
- **操作历史**：记录所有操作和结果
- **语法高亮**：SQL编辑器支持等宽字体
- **一键操作**：复制、保存、执行等快捷功能

## 🔍 使用流程

1. **输入问题**：在问题输入框中输入自然语言问题
2. **生成SQL**：点击"生成SQL"按钮调用API
3. **查看结果**：在"生成的SQL"区域查看API返回的SQL
4. **编辑确认**：复制到"期望SQL"区域并进行必要的修改
5. **预览执行**：（可选）点击"执行预览"测试SQL
6. **保存记录**：点击"保存记录"将数据保存到CSV文件

## 🚨 注意事项

- 确保Text2SQL API服务可访问
- SQL执行预览功能需要正确的数据库配置
- CSV文件会自动创建，无需手动创建
- 服务器默认监听5000端口，确保端口未被占用
- 支持跨域请求，可从不同域名访问

## 🐛 故障排除

### 服务器启动失败
- 检查端口5000是否被占用
- 确保Python环境正确

### API调用失败
- 检查Text2SQL API地址和认证信息
- 确保网络连接正常

### 保存失败
- 检查文件写入权限
- 确保目录存在

### 数据库连接失败
- 检查数据库配置信息
- 确保数据库服务运行正常

## 📞 技术支持

如有问题，请检查：
1. 控制台错误信息
2. 浏览器开发者工具
3. 服务器日志输出