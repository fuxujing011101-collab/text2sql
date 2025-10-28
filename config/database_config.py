"""
数据库配置

包含数据库连接和相关配置信息。
"""

# 默认数据库配置
DATABASE_CONFIG = {
    'host': '10.32.233.18',
    'port': 15432,
    'user': 'pgvector',
    'password': 'pgvector',
    'database': 'agent_dev',
    'charset': 'utf8mb4'
}

# 测试数据库配置
TEST_DATABASE_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': 'password',
    'database': 'test_db',
    'charset': 'utf8mb4'
}

# 数据库连接池配置
CONNECTION_POOL_CONFIG = {
    'max_connections': 10,
    'min_connections': 1,
    'connection_timeout': 30,
    'retry_attempts': 3
}

# 数据库表配置
TABLE_CONFIG = {
    'evaluation_records': 'text2sql_evaluation_records',
    'evaluation_results': 'nl2sql_evaluation_results',
    'batch_summary': 'nl2sql_evaluation_batch_summary',
    'evaluator_configs': 'nl2sql_evaluator_configs'
}