#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证CSV数据是否成功插入到text2sql_evaluation_records表中

该脚本连接数据库并查询最近插入的记录，验证数据插入的正确性。
"""

import sys
import os
import psycopg2
import logging
from datetime import datetime, timedelta

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.database_config import DATABASE_CONFIG

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def connect_to_database():
    """
    连接到PostgreSQL数据库
    """
    try:
        connection = psycopg2.connect(
            host=DATABASE_CONFIG['host'],
            port=DATABASE_CONFIG['port'],
            user=DATABASE_CONFIG['user'],
            password=DATABASE_CONFIG['password'],
            database=DATABASE_CONFIG['database']
        )
        logger.info("数据库连接成功")
        return connection
    except Exception as e:
        logger.error(f"数据库连接失败: {e}")
        return None

def verify_insertion(connection):
    """
    验证数据插入结果
    """
    try:
        cursor = connection.cursor()
        
        # 查询总记录数
        cursor.execute("SELECT COUNT(*) FROM text2sql_evaluation_records")
        total_count = cursor.fetchone()[0]
        logger.info(f"数据库中总记录数: {total_count}")
        
        # 查询最近1小时内插入的记录
        one_hour_ago = datetime.now() - timedelta(hours=1)
        cursor.execute("""
            SELECT COUNT(*) FROM text2sql_evaluation_records 
            WHERE created_at >= %s
        """, (one_hour_ago,))
        recent_count = cursor.fetchone()[0]
        logger.info(f"最近1小时内插入的记录数: {recent_count}")
        
        # 查询最新的几条记录
        cursor.execute("""
            SELECT id, user_question, expect_sql, actual_sql, evaluation_status, created_at
            FROM text2sql_evaluation_records 
            ORDER BY created_at DESC 
            LIMIT 5
        """)
        
        recent_records = cursor.fetchall()
        logger.info("最新的5条记录:")
        for record in recent_records:
            record_id, question, expect_sql, actual_sql, status, created_at = record
            logger.info(f"ID: {record_id}")
            logger.info(f"  问题: {question[:100]}...")
            logger.info("  期望SQL: %s...", (expect_sql[:100] if expect_sql else 'None'))
            logger.info("  实际SQL: %s...", (actual_sql[:100] if actual_sql else 'None'))
            logger.info(f"  状态: {status}")
            logger.info(f"  创建时间: {created_at}")
            logger.info("-" * 50)
        
        # 查询特定ID范围的记录（根据插入脚本的输出）
        cursor.execute("""
            SELECT COUNT(*) FROM text2sql_evaluation_records 
            WHERE id BETWEEN 34 AND 53
        """)
        range_count = cursor.fetchone()[0]
        logger.info(f"ID范围34-53的记录数: {range_count}")
        
        # 验证数据完整性
        cursor.execute("""
            SELECT COUNT(*) FROM text2sql_evaluation_records 
            WHERE user_question IS NOT NULL 
            AND user_question != '' 
            AND expect_sql IS NOT NULL 
            AND expect_sql != ''
        """)
        valid_count = cursor.fetchone()[0]
        logger.info(f"有效记录数（问题和期望SQL不为空）: {valid_count}")
        
        # 查询评估状态分布
        cursor.execute("""
            SELECT evaluation_status, COUNT(*) 
            FROM text2sql_evaluation_records 
            GROUP BY evaluation_status
        """)
        status_distribution = cursor.fetchall()
        logger.info("评估状态分布:")
        for status, count in status_distribution:
            logger.info(f"  {status}: {count}")
        
        return True
        
    except Exception as e:
        logger.error(f"验证过程中发生错误: {e}")
        return False
    finally:
        cursor.close()

def main():
    """
    主函数
    """
    logger.info("开始验证数据库插入结果")
    
    try:
        # 连接数据库
        connection = connect_to_database()
        if not connection:
            logger.error("无法连接到数据库")
            return False
        
        # 验证插入结果
        success = verify_insertion(connection)
        
        if success:
            logger.info("数据验证完成")
            return True
        else:
            logger.error("数据验证失败")
            return False
            
    except Exception as e:
        logger.error(f"验证过程中发生错误: {e}")
        return False
    finally:
        if 'connection' in locals() and connection:
            connection.close()
            logger.info("数据库连接已关闭")

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)