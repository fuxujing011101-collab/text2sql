"""
辅助工具函数

包含SQL标准化、相似度计算等通用工具函数。
"""

import re
from typing import Any
from difflib import SequenceMatcher


def normalize_sql(sql: str) -> str:
    """
    标准化SQL语句，用于比较
    
    Args:
        sql: 原始SQL语句
        
    Returns:
        标准化后的SQL语句
    """
    if not sql:
        return ""
    
    # 移除多余的空白字符
    sql = re.sub(r'\s+', ' ', sql.strip())
    
    # 转换为大写（关键字）
    sql = sql.upper()
    
    # 移除末尾的分号
    sql = sql.rstrip(';')
    
    return sql


def calculate_similarity(str1: str, str2: str) -> float:
    """
    计算两个字符串的相似度
    
    Args:
        str1: 第一个字符串
        str2: 第二个字符串
        
    Returns:
        相似度分数 (0-1)
    """
    if not str1 and not str2:
        return 1.0
    if not str1 or not str2:
        return 0.0
        
    return SequenceMatcher(None, str1, str2).ratio()


def format_sql(sql: str) -> str:
    """
    格式化SQL语句，提高可读性
    
    Args:
        sql: 原始SQL语句
        
    Returns:
        格式化后的SQL语句
    """
    if not sql:
        return ""
    
    # 基本的SQL格式化
    sql = sql.strip()
    
    # 在关键字前后添加换行
    keywords = ['SELECT', 'FROM', 'WHERE', 'GROUP BY', 'ORDER BY', 'HAVING', 'JOIN', 'LEFT JOIN', 'RIGHT JOIN', 'INNER JOIN']
    
    for keyword in keywords:
        sql = re.sub(f'\\b{keyword}\\b', f'\n{keyword}', sql, flags=re.IGNORECASE)
    
    # 清理多余的空行
    sql = re.sub(r'\n\s*\n', '\n', sql)
    
    return sql.strip()


def validate_sql_syntax(sql: str) -> bool:
    """
    简单的SQL语法验证
    
    Args:
        sql: SQL语句
        
    Returns:
        是否为有效的SQL语法
    """
    if not sql:
        return False
    
    sql = sql.strip().upper()
    
    # 检查是否包含基本的SQL关键字
    basic_keywords = ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'DROP', 'ALTER']
    
    return any(keyword in sql for keyword in basic_keywords)


def extract_table_names(sql: str) -> list:
    """
    从SQL语句中提取表名
    
    Args:
        sql: SQL语句
        
    Returns:
        表名列表
    """
    if not sql:
        return []
    
    # 简单的表名提取（可以进一步完善）
    sql = sql.upper()
    tables = []
    
    # 提取FROM子句中的表名
    from_match = re.search(r'FROM\s+(\w+)', sql)
    if from_match:
        tables.append(from_match.group(1))
    
    # 提取JOIN子句中的表名
    join_matches = re.findall(r'JOIN\s+(\w+)', sql)
    tables.extend(join_matches)
    
    return list(set(tables))  # 去重