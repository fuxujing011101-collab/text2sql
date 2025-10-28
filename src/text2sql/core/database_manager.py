"""
数据库管理模块
用于连接PostgreSQL数据库并管理评估记录
"""

import os
import json
import psycopg2
import psycopg2.extras
from typing import Dict, Any, List, Optional
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# PostgreSQL配置
POSTGRESQL_CONFIG = {
    "host": os.environ.get("POSTGRES_HOST", "10.32.233.18"),
    "port": int(os.environ.get("POSTGRES_PORT", "15432")),
    "user": os.environ.get("POSTGRES_USER", "pgvector"),
    "password": os.environ.get("POSTGRES_PASSWORD", "pgvector"),
    "database": os.environ.get("POSTGRES_DATABASE", "agent_dev")
}


class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        初始化数据库管理器
        
        Args:
            config: 数据库配置，如果为None则使用默认配置
        """
        self.config = config or POSTGRESQL_CONFIG
        self.connection = None
        
    def connect(self) -> bool:
        """
        连接数据库
        
        Returns:
            bool: 连接是否成功
        """
        try:
            self.connection = psycopg2.connect(
                host=self.config['host'],
                port=self.config['port'],
                user=self.config['user'],
                password=self.config['password'],
                database=self.config['database']
            )
            self.connection.autocommit = True
            logger.info(f"成功连接到数据库: {self.config['host']}:{self.config['port']}/{self.config['database']}")
            return True
            
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            return False
    
    def disconnect(self):
        """断开数据库连接"""
        if self.connection:
            self.connection.close()
            self.connection = None
            logger.info("数据库连接已断开")
    
    def create_table_if_not_exists(self) -> bool:
        """
        创建评估记录表（如果不存在）
        
        Returns:
            bool: 创建是否成功
        """
        if not self.connection:
            logger.error("数据库未连接")
            return False
            
        try:
            with self.connection.cursor() as cursor:
                # 读取SQL文件内容
                sql_file_path = os.path.join(os.path.dirname(__file__), 'create_evaluation_table.sql')
                
                if os.path.exists(sql_file_path):
                    with open(sql_file_path, 'r', encoding='utf-8') as f:
                        create_table_sql = f.read()
                else:
                    # 如果SQL文件不存在，使用内嵌的SQL
                    create_table_sql = """
                    CREATE TABLE IF NOT EXISTS text2sql_evaluation_records (
                        id SERIAL PRIMARY KEY,
                        user_question TEXT NOT NULL,
                        expect_sql TEXT NOT NULL,
                        actual_sql TEXT,
                        generated_sql TEXT,
                        api_response JSONB,
                        evaluation_status VARCHAR(20) DEFAULT 'pending',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        error_message TEXT,
                        processing_time_ms INTEGER
                    );
                    
                    CREATE INDEX IF NOT EXISTS idx_evaluation_status ON text2sql_evaluation_records(evaluation_status);
                    CREATE INDEX IF NOT EXISTS idx_created_at ON text2sql_evaluation_records(created_at);
                    """
                
                cursor.execute(create_table_sql)
                logger.info("评估记录表创建/验证成功")
                return True
                
        except Exception as e:
            logger.error(f"创建表失败: {e}")
            return False
    
    def insert_evaluation_record(self, record: Dict[str, Any]) -> Optional[int]:
        """
        插入评估记录
        
        Args:
            record: 评估记录数据
                - user_question: str, 用户问题
                - expect_sql: str, 期望SQL
                - actual_sql: str, 实际SQL
                - generated_sql: str, 生成的SQL
                - api_response: dict, API响应
                - evaluation_status: str, 评估状态
                - error_message: str, 错误信息
                - processing_time_ms: int, 处理时间
                
        Returns:
            Optional[int]: 插入记录的ID，失败返回None
        """
        if not self.connection:
            logger.error("数据库未连接")
            return None
            
        try:
            with self.connection.cursor() as cursor:
                insert_sql = """
                INSERT INTO text2sql_evaluation_records 
                (user_question, expect_sql, actual_sql, generated_sql, api_response, 
                 evaluation_status, error_message, processing_time_ms, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """
                
                now = datetime.now()
                values = (
                    record.get('user_question', ''),
                    record.get('expect_sql', ''),
                    record.get('actual_sql', ''),
                    record.get('generated_sql', ''),
                    json.dumps(record.get('api_response')) if record.get('api_response') else None,
                    record.get('evaluation_status', 'pending'),
                    record.get('error_message', ''),
                    record.get('processing_time_ms', 0),
                    now,
                    now
                )
                
                cursor.execute(insert_sql, values)
                record_id = cursor.fetchone()[0]
                
                logger.debug(f"插入评估记录成功，ID: {record_id}")
                return record_id
                
        except Exception as e:
            logger.error(f"插入评估记录失败: {e}")
            return None
    
    def batch_insert_evaluation_records(self, records: List[Dict[str, Any]]) -> List[Optional[int]]:
        """
        批量插入评估记录
        
        Args:
            records: 评估记录列表
            
        Returns:
            List[Optional[int]]: 插入记录的ID列表
        """
        if not self.connection:
            logger.error("数据库未连接")
            return [None] * len(records)
            
        record_ids = []
        
        try:
            with self.connection.cursor() as cursor:
                insert_sql = """
                INSERT INTO text2sql_evaluation_records 
                (user_question, expect_sql, actual_sql, generated_sql, api_response, 
                 evaluation_status, error_message, processing_time_ms, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """
                
                now = datetime.now()
                
                for record in records:
                    values = (
                        record.get('user_question', ''),
                        record.get('expect_sql', ''),
                        record.get('actual_sql', ''),
                        record.get('generated_sql', ''),
                        json.dumps(record.get('api_response')) if record.get('api_response') else None,
                        record.get('evaluation_status', 'pending'),
                        record.get('error_message', ''),
                        record.get('processing_time_ms', 0),
                        now,
                        now
                    )
                    
                    try:
                        cursor.execute(insert_sql, values)
                        record_id = cursor.fetchone()[0]
                        record_ids.append(record_id)
                        logger.debug(f"插入记录成功，ID: {record_id}")
                    except Exception as e:
                        logger.error(f"插入单条记录失败: {e}")
                        record_ids.append(None)
                
                logger.info(f"批量插入完成，成功: {sum(1 for id in record_ids if id is not None)}/{len(records)}")
                return record_ids
                
        except Exception as e:
            logger.error(f"批量插入评估记录失败: {e}")
            return [None] * len(records)
    
    def get_evaluation_records(self, limit: int = 100, status: str = None) -> List[Dict[str, Any]]:
        """
        获取评估记录
        
        Args:
            limit: 限制返回记录数
            status: 过滤状态
            
        Returns:
            List[Dict]: 评估记录列表
        """
        if not self.connection:
            logger.error("数据库未连接")
            return []
            
        try:
            with self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                if status:
                    sql = """
                    SELECT * FROM text2sql_evaluation_records 
                    WHERE evaluation_status = %s 
                    ORDER BY created_at DESC 
                    LIMIT %s
                    """
                    cursor.execute(sql, (status, limit))
                else:
                    sql = """
                    SELECT * FROM text2sql_evaluation_records 
                    ORDER BY created_at DESC 
                    LIMIT %s
                    """
                    cursor.execute(sql, (limit,))
                
                records = cursor.fetchall()
                return [dict(record) for record in records]
                
        except Exception as e:
            logger.error(f"获取评估记录失败: {e}")
            return []
    
    def fetch_all(self, query: str, params: List[Any] = None) -> List[tuple]:
        """
        执行查询并返回所有结果
        
        Args:
            query: SQL查询语句
            params: 查询参数
            
        Returns:
            List[tuple]: 查询结果列表
        """
        if not self.connection:
            logger.error("数据库未连接")
            return []
            
        try:
            with self.connection.cursor() as cursor:
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                return cursor.fetchall()
                
        except Exception as e:
            logger.error(f"查询执行失败: {e}")
            return []
    
    def execute_query(self, query: str, params: List[Any] = None) -> bool:
        """
        执行SQL语句（INSERT, UPDATE, DELETE等）
        
        Args:
            query: SQL语句
            params: 参数列表
            
        Returns:
            bool: 执行是否成功
        """
        if not self.connection:
            logger.error("数据库未连接")
            return False
            
        try:
            with self.connection.cursor() as cursor:
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                return True
                
        except Exception as e:
            logger.error(f"SQL执行失败: {e}")
            return False
    
    def fetch_records(self, table_name: str, limit: int = None, status_filter: str = None) -> List[Dict[str, Any]]:
        """
        从指定表获取记录
        
        Args:
            table_name: 表名
            limit: 限制返回记录数
            status_filter: 状态过滤条件
            
        Returns:
            List[Dict]: 记录列表
        """
        if not self.connection:
            logger.error("数据库未连接")
            return []
            
        try:
            with self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                conditions = []
                params = []
                
                if status_filter:
                    conditions.append("evaluation_status = %s")
                    params.append(status_filter)
                
                where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
                limit_clause = f" LIMIT {limit}" if limit else ""
                
                query = f"SELECT * FROM {table_name}{where_clause} ORDER BY created_at DESC{limit_clause}"
                
                cursor.execute(query, params)
                records = cursor.fetchall()
                return [dict(record) for record in records]
                
        except Exception as e:
            logger.error(f"获取记录失败: {e}")
            return []

    def update_evaluation_status(self, record_id: int, status: str, error_message: str = None) -> bool:
        """
        更新评估记录状态
        
        Args:
            record_id: 记录ID
            status: 新状态
            error_message: 错误信息
            
        Returns:
            bool: 更新是否成功
        """
        if not self.connection:
            logger.error("数据库未连接")
            return False
            
        try:
            with self.connection.cursor() as cursor:
                sql = """
                UPDATE text2sql_evaluation_records 
                SET evaluation_status = %s, error_message = %s, updated_at = %s
                WHERE id = %s
                """
                
                cursor.execute(sql, (status, error_message, datetime.now(), record_id))
                
                if cursor.rowcount > 0:
                    logger.debug(f"更新记录状态成功，ID: {record_id}, 状态: {status}")
                    return True
                else:
                    logger.warning(f"未找到要更新的记录，ID: {record_id}")
                    return False
                    
        except Exception as e:
            logger.error(f"更新评估记录状态失败: {e}")
            return False


def main():
    """测试函数"""
    db_manager = DatabaseManager()
    
    # 连接数据库
    if not db_manager.connect():
        print("数据库连接失败")
        return
    
    # 创建表
    if not db_manager.create_table_if_not_exists():
        print("创建表失败")
        return
    
    # 测试插入记录
    test_record = {
        'user_question': '测试问题',
        'expect_sql': 'SELECT * FROM test',
        'actual_sql': 'SELECT * FROM test',
        'generated_sql': 'SELECT * FROM test',
        'api_response': {'success': True, 'sql': 'SELECT * FROM test'},
        'evaluation_status': 'success',
        'processing_time_ms': 100
    }
    
    record_id = db_manager.insert_evaluation_record(test_record)
    if record_id:
        print(f"插入测试记录成功，ID: {record_id}")
        
        # 获取记录
        records = db_manager.get_evaluation_records(limit=5)
        print(f"获取到{len(records)}条记录")
    
    # 断开连接
    db_manager.disconnect()


if __name__ == "__main__":
    main()