#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将CSV文件数据插入到text2sql_evaluation_records表中

该脚本读取additional_questions_with_actual.csv文件，
并将数据插入到PostgreSQL数据库的text2sql_evaluation_records表中。
"""

import csv
import sys
import os
import psycopg2
from datetime import datetime
import json
import logging

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.database_config import DATABASE_CONFIG

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def read_csv_with_encoding(file_path):
    """
    使用多种编码尝试读取CSV文件
    """
    encodings = ['utf-8', 'gbk', 'gb2312', 'utf-8-sig', 'latin1']
    
    for encoding in encodings:
        try:
            logger.info(f"尝试使用 {encoding} 编码读取文件")
            with open(file_path, 'r', encoding=encoding, newline='') as file:
                # 读取第一行检查是否成功
                first_line = file.readline()
                file.seek(0)  # 重置文件指针
                
                reader = csv.DictReader(file)
                rows = []
                for row in reader:
                    # 过滤掉None键
                    filtered_row = {k: v for k, v in row.items() if k is not None}
                    rows.append(filtered_row)
                
                logger.info(f"成功使用 {encoding} 编码读取 {len(rows)} 行数据")
                return rows
                
        except UnicodeDecodeError:
            logger.warning(f"使用 {encoding} 编码读取失败，尝试下一种编码")
            continue
        except Exception as e:
            logger.error(f"使用 {encoding} 编码读取时发生错误: {e}")
            continue
    
    raise Exception("无法使用任何编码读取CSV文件")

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

def insert_records_to_db(connection, records):
    """
    将记录批量插入到数据库
    """
    try:
        cursor = connection.cursor()
        
        insert_sql = """
        INSERT INTO text2sql_evaluation_records 
        (user_question, expect_sql, actual_sql, generated_sql, api_response, 
         evaluation_status, error_message, processing_time_ms, created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """
        
        inserted_ids = []
        now = datetime.now()
        
        for record in records:
            values = (
                record.get('user_question', ''),
                record.get('expect_sql', ''),
                record.get('actual_sql', ''),
                None,  # generated_sql - CSV中没有这个字段
                None,  # api_response - CSV中没有这个字段
                'pending',  # evaluation_status - 默认为pending
                None,  # error_message
                None,  # processing_time_ms
                now,   # created_at
                now    # updated_at
            )
            
            cursor.execute(insert_sql, values)
            record_id = cursor.fetchone()[0]
            inserted_ids.append(record_id)
            
            logger.info(f"插入记录 ID: {record_id}, 问题: {record.get('user_question', '')[:50]}...")
        
        connection.commit()
        logger.info(f"成功插入 {len(inserted_ids)} 条记录")
        return inserted_ids
        
    except Exception as e:
        logger.error(f"插入记录失败: {e}")
        connection.rollback()
        return []
    finally:
        cursor.close()

def main():
    """
    主函数
    """
    # CSV文件路径
    csv_file_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'examples',
        'additional_questions_with_actual.csv'
    )
    
    logger.info(f"开始处理CSV文件: {csv_file_path}")
    
    # 检查文件是否存在
    if not os.path.exists(csv_file_path):
        logger.error(f"CSV文件不存在: {csv_file_path}")
        return False
    
    try:
        # 读取CSV文件
        records = read_csv_with_encoding(csv_file_path)
        logger.info(f"从CSV文件读取到 {len(records)} 条记录")
        
        # 连接数据库
        connection = connect_to_database()
        if not connection:
            logger.error("无法连接到数据库")
            return False
        
        # 插入记录
        inserted_ids = insert_records_to_db(connection, records)
        
        if inserted_ids:
            logger.info(f"数据插入完成，共插入 {len(inserted_ids)} 条记录")
            logger.info(f"插入的记录ID范围: {min(inserted_ids)} - {max(inserted_ids)}")
            return True
        else:
            logger.error("数据插入失败")
            return False
            
    except Exception as e:
        logger.error(f"处理过程中发生错误: {e}")
        return False
    finally:
        if 'connection' in locals() and connection:
            connection.close()
            logger.info("数据库连接已关闭")

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)