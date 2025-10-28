#!/usr/bin/env python3
"""
Text2SQL自动化评估脚本
整合CSV读取、API调用和数据库存储功能
"""

import os
import sys
import time
import argparse
from typing import List, Dict, Any
import logging

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.text2sql.processors.csv_processor import CSVProcessor
from src.text2sql.core.api_client import Text2SQLAPIClient
from src.text2sql.core.database_manager import DatabaseManager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('text2sql_automation.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class Text2SQLAutomation:
    """Text2SQL自动化评估器"""
    
    def __init__(self, csv_file_path: str, api_url: str = None, batch_size: int = 5, delay_seconds: float = 0.5):
        """
        初始化自动化评估器
        
        Args:
            csv_file_path: CSV文件路径
            api_url: API地址
            batch_size: 批处理大小
            delay_seconds: API调用间隔时间
        """
        self.csv_file_path = csv_file_path
        self.batch_size = batch_size
        self.delay_seconds = delay_seconds
        
        # 初始化组件
        self.csv_processor = CSVProcessor(csv_file_path)
        self.api_client = Text2SQLAPIClient(api_url)
        self.db_manager = DatabaseManager()
        
        # 统计信息
        self.stats = {
            'total_records': 0,
            'processed_records': 0,
            'successful_api_calls': 0,
            'failed_api_calls': 0,
            'successful_db_inserts': 0,
            'failed_db_inserts': 0,
            'start_time': None,
            'end_time': None
        }
    
    def setup(self) -> bool:
        """
        设置和初始化
        
        Returns:
            bool: 设置是否成功
        """
        logger.info("开始设置自动化评估器...")
        
        # 验证CSV文件
        if not self.csv_processor.validate_file():
            logger.error("CSV文件验证失败")
            return False
        
        # 连接数据库
        if not self.db_manager.connect():
            logger.error("数据库连接失败")
            return False
        
        # 创建表
        if not self.db_manager.create_table_if_not_exists():
            logger.error("数据库表创建失败")
            return False
        
        logger.info("自动化评估器设置完成")
        return True
    
    def cleanup(self):
        """清理资源"""
        if self.db_manager:
            self.db_manager.disconnect()
        logger.info("资源清理完成")
    
    def process_single_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理单条记录
        
        Args:
            record: CSV记录
            
        Returns:
            Dict: 处理结果
        """
        logger.info(f"处理第{record['row_number']}行记录: {record['user_question'][:50]}...")
        
        # 调用API生成SQL
        api_result = self.api_client.generate_sql(record['user_question'])
        
        # 准备数据库记录
        db_record = {
            'user_question': record['user_question'],
            'expect_sql': record['expect_sql'],
            'actual_sql': record['actual_sql'],
            'generated_sql': api_result.get('sql', ''),
            'api_response': api_result.get('metadata'),
            'evaluation_status': 'success' if api_result['success'] else 'failed',
            'error_message': api_result.get('error', ''),
            'processing_time_ms': api_result.get('processing_time_ms', 0)
        }
        
        # 插入数据库
        record_id = self.db_manager.insert_evaluation_record(db_record)
        
        # 更新统计
        self.stats['processed_records'] += 1
        if api_result['success']:
            self.stats['successful_api_calls'] += 1
        else:
            self.stats['failed_api_calls'] += 1
            
        if record_id:
            self.stats['successful_db_inserts'] += 1
        else:
            self.stats['failed_db_inserts'] += 1
        
        return {
            'row_number': record['row_number'],
            'api_success': api_result['success'],
            'db_success': record_id is not None,
            'record_id': record_id,
            'generated_sql': api_result.get('sql', ''),
            'error': api_result.get('error', ''),
            'processing_time_ms': api_result.get('processing_time_ms', 0)
        }
    
    def process_batch(self, batch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        处理一批记录
        
        Args:
            batch: 记录批次
            
        Returns:
            List[Dict]: 处理结果列表
        """
        logger.info(f"开始处理批次，包含{len(batch)}条记录")
        
        results = []
        for i, record in enumerate(batch):
            result = self.process_single_record(record)
            results.append(result)
            
            # 添加延迟（除了最后一条记录）
            if self.delay_seconds > 0 and i < len(batch) - 1:
                time.sleep(self.delay_seconds)
        
        return results
    
    def run(self) -> bool:
        """
        运行自动化评估
        
        Returns:
            bool: 运行是否成功
        """
        logger.info("开始运行Text2SQL自动化评估")
        self.stats['start_time'] = time.time()
        
        try:
            # 设置
            if not self.setup():
                return False
            
            # 读取CSV数据
            logger.info("读取CSV数据...")
            data = self.csv_processor.read_csv()
            if not data:
                logger.error("没有读取到有效数据")
                return False
            
            self.stats['total_records'] = len(data)
            logger.info(f"共读取到{len(data)}条记录")
            
            # 分批处理
            batches = self.csv_processor.get_batch_data(self.batch_size)
            total_batches = len(batches)
            
            logger.info(f"开始分批处理，共{total_batches}批")
            
            all_results = []
            for batch_num, batch in enumerate(batches, 1):
                logger.info(f"处理第{batch_num}/{total_batches}批")
                
                batch_results = self.process_batch(batch)
                all_results.extend(batch_results)
                
                # 显示进度
                progress = (batch_num / total_batches) * 100
                logger.info(f"进度: {progress:.1f}% ({self.stats['processed_records']}/{self.stats['total_records']})")
            
            # 完成统计
            self.stats['end_time'] = time.time()
            self.print_summary()
            
            return True
            
        except Exception as e:
            logger.error(f"运行过程中发生错误: {e}")
            return False
        finally:
            self.cleanup()
    
    def print_summary(self):
        """打印执行摘要"""
        duration = self.stats['end_time'] - self.stats['start_time']
        
        logger.info("=" * 60)
        logger.info("执行摘要")
        logger.info("=" * 60)
        logger.info(f"总记录数: {self.stats['total_records']}")
        logger.info(f"已处理记录数: {self.stats['processed_records']}")
        logger.info(f"API调用成功: {self.stats['successful_api_calls']}")
        logger.info(f"API调用失败: {self.stats['failed_api_calls']}")
        logger.info(f"数据库插入成功: {self.stats['successful_db_inserts']}")
        logger.info(f"数据库插入失败: {self.stats['failed_db_inserts']}")
        logger.info(f"总耗时: {duration:.2f}秒")
        
        if self.stats['processed_records'] > 0:
            api_success_rate = (self.stats['successful_api_calls'] / self.stats['processed_records']) * 100
            db_success_rate = (self.stats['successful_db_inserts'] / self.stats['processed_records']) * 100
            avg_time_per_record = duration / self.stats['processed_records']
            
            logger.info(f"API成功率: {api_success_rate:.1f}%")
            logger.info(f"数据库成功率: {db_success_rate:.1f}%")
            logger.info(f"平均每条记录处理时间: {avg_time_per_record:.2f}秒")
        
        logger.info("=" * 60)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='Text2SQL自动化评估脚本')
    parser.add_argument('--csv', default=r'e:\WorkSpace\text2sql\example\test.csv',
                       help='CSV文件路径')
    parser.add_argument('--api-url', default='http://10.32.155.115:8002/api/text2sql/generate',
                       help='Text2SQL API地址')
    parser.add_argument('--batch-size', type=int, default=5,
                       help='批处理大小')
    parser.add_argument('--delay', type=float, default=0.5,
                       help='API调用间隔时间（秒）')
    parser.add_argument('--log-level', default='INFO',
                       choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       help='日志级别')
    
    args = parser.parse_args()
    
    # 设置日志级别
    logging.getLogger().setLevel(getattr(logging, args.log_level))
    
    # 创建自动化评估器
    automation = Text2SQLAutomation(
        csv_file_path=args.csv,
        api_url=args.api_url,
        batch_size=args.batch_size,
        delay_seconds=args.delay
    )
    
    # 运行评估
    success = automation.run()
    
    if success:
        logger.info("自动化评估完成")
        sys.exit(0)
    else:
        logger.error("自动化评估失败")
        sys.exit(1)


if __name__ == "__main__":
    main()