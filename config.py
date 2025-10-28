# -*- coding: utf-8 -*-
"""
Text2SQL评估系统配置文件
"""

# 数据库连接配置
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

# 评估配置
EVALUATION_CONFIG = {
    'csv_file_path': 'example/test_clean.csv',
    'timeout_seconds': 30,  # SQL执行超时时间
    'max_rows': 1000,  # 最大返回行数
    'case_sensitive': False,  # SQL比较是否区分大小写
    'normalize_whitespace': True,  # 是否标准化空白字符
}

# 输出配置
OUTPUT_CONFIG = {
    'report_file': 'evaluation_report.json',
    'detailed_report_file': 'detailed_evaluation_report.txt',
    'enable_console_output': True,
    'enable_file_output': True
}