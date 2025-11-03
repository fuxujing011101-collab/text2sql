#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
计算text2sql_evaluation_records表中expect_sql的复杂度并更新到数据库
基于query_evaluation_data.py中的复杂度计算函数
"""

import os
import sys
import psycopg2
import psycopg2.extras
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from config.database_config import DATABASE_CONFIG

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SQLComplexityCalculator:
    """SQL复杂度计算器"""
    
    def __init__(self):
        """初始化数据库连接"""
        self.connection = None
        self.connect_to_database()
    
    def connect_to_database(self):
        """连接到数据库"""
        try:
            self.connection = psycopg2.connect(
                host=DATABASE_CONFIG['host'],
                port=DATABASE_CONFIG['port'],
                user=DATABASE_CONFIG['user'],
                password=DATABASE_CONFIG['password'],
                database=DATABASE_CONFIG['database']
            )
            logger.info(f"成功连接到数据库: {DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}")
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            sys.exit(1)
    
    def calculate_sql_complexity(self, sql: str) -> float:
        """
        计算SQL复杂度分数
        基于query_evaluation_data.py中的复杂度计算函数
        """
        if not sql:
            return 0.0
        
        sql_upper = sql.upper()
        complexity_score = 0.0
        
        # 基础分数
        complexity_score += 1.0
        
        # 关键字复杂度
        keywords = {
            'SELECT': 0.5, 'FROM': 0.5, 'WHERE': 1.0, 'GROUP BY': 2.0,
            'HAVING': 2.0, 'ORDER BY': 1.0, 'JOIN': 2.0, 'INNER JOIN': 2.0,
            'LEFT JOIN': 2.5, 'RIGHT JOIN': 2.5, 'FULL JOIN': 3.0,
            'UNION': 2.0, 'SUBQUERY': 3.0, 'EXISTS': 2.5, 'IN': 1.5,
            'CASE': 2.0, 'WHEN': 1.0, 'WITH': 3.0
        }
        
        for keyword, score in keywords.items():
            if keyword in sql_upper:
                complexity_score += score
        
        # 子查询复杂度
        subquery_count = sql_upper.count('(SELECT')
        complexity_score += subquery_count * 2.0
        
        # 函数复杂度
        functions = ['COUNT', 'SUM', 'AVG', 'MAX', 'MIN', 'DISTINCT']
        for func in functions:
            if func in sql_upper:
                complexity_score += 0.5
        
        # 日期函数复杂度
        date_functions = ['DATE_FORMAT', 'DATE_SUB', 'DATE_ADD', 'NOW()', 'CURDATE()', 'INTERVAL']
        for func in date_functions:
            if func in sql_upper:
                complexity_score += 0.8
        
        # 窗口函数复杂度
        window_functions = ['ROW_NUMBER', 'RANK', 'DENSE_RANK', 'OVER', 'PARTITION BY']
        for func in window_functions:
            if func in sql_upper:
                complexity_score += 1.5
        
        return min(complexity_score, 10.0)  # 限制最大复杂度为10
    
    def check_complexity_column_exists(self) -> bool:
        """检查复杂度字段是否已存在"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = 'text2sql_evaluation_records' 
                    AND column_name = 'sql_complexity_score'
                """)
                result = cursor.fetchone()
                return result is not None
        except Exception as e:
            logger.error(f"检查字段是否存在失败: {e}")
            return False
    
    def add_complexity_column(self) -> bool:
        """添加复杂度字段到表中"""
        try:
            with self.connection.cursor() as cursor:
                # 添加复杂度字段
                cursor.execute("""
                    ALTER TABLE text2sql_evaluation_records 
                    ADD COLUMN IF NOT EXISTS sql_complexity_score DECIMAL(5,2) DEFAULT 0.0
                """)
                
                # 添加字段注释
                cursor.execute("""
                    COMMENT ON COLUMN text2sql_evaluation_records.sql_complexity_score 
                    IS 'SQL复杂度分数，范围0-10'
                """)
                
                self.connection.commit()
                logger.info("成功添加sql_complexity_score字段")
                return True
        except Exception as e:
            logger.error(f"添加复杂度字段失败: {e}")
            self.connection.rollback()
            return False
    
    def get_records_without_complexity(self, limit: int = None) -> List[Dict[str, Any]]:
        """获取没有计算复杂度的记录"""
        try:
            with self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                sql = """
                SELECT id, expect_sql, sql_complexity_score
                FROM text2sql_evaluation_records 
                WHERE expect_sql IS NOT NULL 
                  AND expect_sql != ''
                  AND (sql_complexity_score IS NULL OR sql_complexity_score = 0.0)
                ORDER BY id
                """
                
                if limit:
                    sql += f" LIMIT {limit}"
                
                cursor.execute(sql)
                records = cursor.fetchall()
                
                # 转换为字典列表
                result = []
                for record in records:
                    result.append({
                        'id': record['id'],
                        'expect_sql': record['expect_sql'],
                        'current_complexity': record['sql_complexity_score']
                    })
                
                logger.info(f"找到 {len(result)} 条需要计算复杂度的记录")
                return result
                
        except Exception as e:
            logger.error(f"查询记录失败: {e}")
            return []
    
    def update_complexity_score(self, record_id: int, complexity_score: float) -> bool:
        """更新记录的复杂度分数"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE text2sql_evaluation_records 
                    SET sql_complexity_score = %s, updated_at = %s
                    WHERE id = %s
                """, (complexity_score, datetime.now(), record_id))
                
                self.connection.commit()
                return True
        except Exception as e:
            logger.error(f"更新记录 {record_id} 复杂度失败: {e}")
            self.connection.rollback()
            return False
    
    def batch_update_complexity(self, records: List[Dict[str, Any]]) -> int:
        """批量更新复杂度分数"""
        updated_count = 0
        
        try:
            with self.connection.cursor() as cursor:
                update_data = []
                for record in records:
                    complexity_score = self.calculate_sql_complexity(record['expect_sql'])
                    update_data.append((complexity_score, datetime.now(), record['id']))
                
                # 批量更新
                cursor.executemany("""
                    UPDATE text2sql_evaluation_records 
                    SET sql_complexity_score = %s, updated_at = %s
                    WHERE id = %s
                """, update_data)
                
                updated_count = cursor.rowcount
                self.connection.commit()
                logger.info(f"批量更新了 {updated_count} 条记录的复杂度")
                
        except Exception as e:
            logger.error(f"批量更新复杂度失败: {e}")
            self.connection.rollback()
            
        return updated_count
    
    def calculate_and_update_all(self, batch_size: int = 100, limit: int = None) -> Dict[str, Any]:
        """计算并更新所有记录的复杂度"""
        logger.info("开始计算SQL复杂度...")
        
        # 检查并添加复杂度字段
        if not self.check_complexity_column_exists():
            logger.info("复杂度字段不存在，正在添加...")
            if not self.add_complexity_column():
                logger.error("添加复杂度字段失败")
                return {'success': False, 'error': '添加复杂度字段失败'}
        else:
            logger.info("复杂度字段已存在")
        
        # 获取需要计算复杂度的记录
        records = self.get_records_without_complexity(limit)
        
        if not records:
            logger.info("没有需要计算复杂度的记录")
            return {'success': True, 'updated_count': 0, 'message': '没有需要更新的记录'}
        
        # 分批处理
        total_updated = 0
        complexity_stats = {'min': 10.0, 'max': 0.0, 'total': 0.0, 'count': 0}
        
        for i in range(0, len(records), batch_size):
            batch = records[i:i + batch_size]
            logger.info(f"处理第 {i//batch_size + 1} 批，共 {len(batch)} 条记录")
            
            # 计算复杂度并收集统计信息
            for record in batch:
                complexity = self.calculate_sql_complexity(record['expect_sql'])
                record['complexity'] = complexity
                
                # 更新统计信息
                complexity_stats['min'] = min(complexity_stats['min'], complexity)
                complexity_stats['max'] = max(complexity_stats['max'], complexity)
                complexity_stats['total'] += complexity
                complexity_stats['count'] += 1
            
            # 批量更新
            updated_count = self.batch_update_complexity(batch)
            total_updated += updated_count
        
        # 计算平均值
        avg_complexity = complexity_stats['total'] / complexity_stats['count'] if complexity_stats['count'] > 0 else 0
        
        logger.info(f"复杂度计算完成！")
        logger.info(f"总更新记录数: {total_updated}")
        logger.info(f"复杂度统计: 最小值={complexity_stats['min']:.2f}, 最大值={complexity_stats['max']:.2f}, 平均值={avg_complexity:.2f}")
        
        return {
            'success': True,
            'updated_count': total_updated,
            'complexity_stats': {
                'min': complexity_stats['min'],
                'max': complexity_stats['max'],
                'average': round(avg_complexity, 2),
                'count': complexity_stats['count']
            }
        }
    
    def get_complexity_statistics(self) -> Dict[str, Any]:
        """获取复杂度统计信息"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_records,
                        COUNT(CASE WHEN sql_complexity_score > 0 THEN 1 END) as calculated_records,
                        MIN(sql_complexity_score) as min_complexity,
                        MAX(sql_complexity_score) as max_complexity,
                        AVG(sql_complexity_score) as avg_complexity,
                        COUNT(CASE WHEN sql_complexity_score <= 2 THEN 1 END) as simple_count,
                        COUNT(CASE WHEN sql_complexity_score > 2 AND sql_complexity_score <= 5 THEN 1 END) as medium_count,
                        COUNT(CASE WHEN sql_complexity_score > 5 THEN 1 END) as complex_count
                    FROM text2sql_evaluation_records 
                    WHERE expect_sql IS NOT NULL AND expect_sql != ''
                """)
                
                result = cursor.fetchone()
                
                if result:
                    total = result[0]
                    calculated = result[1]
                    
                    return {
                        'total_records': total,
                        'calculated_records': calculated,
                        'pending_records': total - calculated,
                        'min_complexity': float(result[2]) if result[2] else 0.0,
                        'max_complexity': float(result[3]) if result[3] else 0.0,
                        'avg_complexity': float(result[4]) if result[4] else 0.0,
                        'distribution': {
                            'simple': result[5],  # <= 2
                            'medium': result[6],  # 2-5
                            'complex': result[7]  # > 5
                        }
                    }
                else:
                    return {'error': '无法获取统计信息'}
                    
        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            return {'error': str(e)}
    
    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            logger.info("数据库连接已关闭")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='计算SQL复杂度并更新到数据库')
    parser.add_argument('--limit', type=int, help='限制处理的记录数量')
    parser.add_argument('--batch-size', type=int, default=100, help='批处理大小')
    parser.add_argument('--stats-only', action='store_true', help='仅显示统计信息，不进行计算')
    
    args = parser.parse_args()
    
    calculator = SQLComplexityCalculator()
    
    try:
        if args.stats_only:
            # 仅显示统计信息
            stats = calculator.get_complexity_statistics()
            if 'error' in stats:
                print(f"❌ 获取统计信息失败: {stats['error']}")
            else:
                print("\n📊 SQL复杂度统计信息:")
                print(f"  总记录数: {stats['total_records']}")
                print(f"  已计算复杂度: {stats['calculated_records']}")
                print(f"  待计算记录: {stats['pending_records']}")
                if stats['calculated_records'] > 0:
                    print(f"  复杂度范围: {stats['min_complexity']:.2f} - {stats['max_complexity']:.2f}")
                    print(f"  平均复杂度: {stats['avg_complexity']:.2f}")
                    print(f"  复杂度分布:")
                    print(f"    简单 (≤2): {stats['distribution']['simple']} 条")
                    print(f"    中等 (2-5): {stats['distribution']['medium']} 条")
                    print(f"    复杂 (>5): {stats['distribution']['complex']} 条")
        else:
            # 计算并更新复杂度
            result = calculator.calculate_and_update_all(
                batch_size=args.batch_size,
                limit=args.limit
            )
            
            if result['success']:
                print(f"✅ 复杂度计算完成！")
                print(f"   更新记录数: {result['updated_count']}")
                if 'complexity_stats' in result:
                    stats = result['complexity_stats']
                    print(f"   复杂度统计: 最小={stats['min']:.2f}, 最大={stats['max']:.2f}, 平均={stats['average']:.2f}")
            else:
                print(f"❌ 复杂度计算失败: {result.get('error', '未知错误')}")
    
    except Exception as e:
        print(f"❌ 执行过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        calculator.close()


if __name__ == "__main__":
    main()