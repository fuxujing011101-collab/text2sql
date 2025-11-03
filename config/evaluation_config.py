#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NL2SQL评估系统配置文件
"""

# 数据库配置
DATABASE_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': 'password',
    'database': 'test_db',
    'charset': 'utf8mb4'
}

# 评估配置
EVALUATION_CONFIG = {
    # CSV文件路径
    'csv_file_path': r"e:\WorkSpace\text2sql\examples\test.csv",
    
    # 相似度权重配置
    'similarity_weights': {
        'column_similarity': 0.3,      # 列结构相似度权重
        'row_similarity': 0.3,         # 行数相似度权重
        'content_similarity': 0.4      # 内容相似度权重
    },
    
    # 评估阈值
    'thresholds': {
        'high_similarity': 0.8,        # 高相似度阈值
        'medium_similarity': 0.5,      # 中等相似度阈值
        'low_similarity': 0.2          # 低相似度阈值
    },
    
    # SQL执行配置
    'sql_execution': {
        'timeout': 30,                 # SQL执行超时时间（秒）
        'max_rows': 10000,            # 最大返回行数
        'allowed_statements': ['SELECT']  # 允许的SQL语句类型
    },
    
    # 报告配置
    'report': {
        'include_sql_details': True,   # 是否包含SQL详情
        'include_result_preview': True, # 是否包含结果预览
        'max_preview_rows': 5,         # 结果预览最大行数
        'output_format': 'json'        # 输出格式：json, csv, html
    }
}

# 文件路径配置
FILE_PATHS = {
    'input_csv': r"e:\WorkSpace\text2sql\example\test.csv",
    'output_report': r"e:\WorkSpace\text2sql\evaluation_report_result_set.json",
    'log_file': r"e:\WorkSpace\text2sql\evaluation.log"
}

# 日志配置
LOGGING_CONFIG = {
    'level': 'INFO',
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'file_handler': True,
    'console_handler': True
}