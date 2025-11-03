"""
CSV文件处理模块
用于读取和处理test.csv文件中的数据
"""

import csv
import os
from typing import List, Dict, Any
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class CSVProcessor:
    """CSV文件处理器"""
    
    def __init__(self, csv_file_path: str):
        """
        初始化CSV处理器
        
        Args:
            csv_file_path: CSV文件路径
        """
        self.csv_file_path = csv_file_path
        self.data = []
        
    def validate_file(self) -> bool:
        """
        验证CSV文件是否存在且可读
        
        Returns:
            bool: 文件是否有效
        """
        if not os.path.exists(self.csv_file_path):
            logger.error(f"CSV文件不存在: {self.csv_file_path}")
            return False
            
        if not os.path.isfile(self.csv_file_path):
            logger.error(f"路径不是文件: {self.csv_file_path}")
            return False
            
        try:
            with open(self.csv_file_path, 'r', encoding='utf-8') as f:
                f.read(1)  # 尝试读取一个字符
            return True
        except Exception as e:
            logger.error(f"文件读取失败: {e}")
            return False
    
    def read_csv(self) -> List[Dict[str, Any]]:
        """
        读取CSV文件并返回数据列表
        
        Returns:
            List[Dict]: 包含所有行数据的列表
        """
        if not self.validate_file():
            return []
            
        try:
            with open(self.csv_file_path, 'r', encoding='utf-8') as file:
                # 使用csv.DictReader自动处理表头
                reader = csv.DictReader(file)
                
                # 验证必需的列是否存在
                required_columns = ['user_question', 'expect_sql', 'actual_sql']
                if not all(col in reader.fieldnames for col in required_columns):
                    logger.error(f"CSV文件缺少必需的列: {required_columns}")
                    logger.error(f"实际列名: {reader.fieldnames}")
                    return []
                
                data = []
                for row_num, row in enumerate(reader, start=2):  # 从第2行开始计数（第1行是表头）
                    # 清理数据
                    cleaned_row = {
                        'row_number': row_num,
                        'user_question': row['user_question'].strip(),
                        'expect_sql': row['expect_sql'].strip(),
                        'actual_sql': row['actual_sql'].strip() if row['actual_sql'] else ''
                    }
                    
                    # 验证必需字段
                    if not cleaned_row['user_question']:
                        logger.warning(f"第{row_num}行: user_question为空，跳过")
                        continue
                        
                    if not cleaned_row['expect_sql']:
                        logger.warning("第%d行: expect_sql为空，跳过", row_num)
                        continue
                    
                    data.append(cleaned_row)
                
                self.data = data
                logger.info(f"成功读取CSV文件，共{len(data)}条有效记录")
                return data
                
        except Exception as e:
            logger.error(f"读取CSV文件失败: {e}")
            return []
    
    def get_data(self) -> List[Dict[str, Any]]:
        """
        获取已读取的数据
        
        Returns:
            List[Dict]: 数据列表
        """
        return self.data
    
    def get_data_count(self) -> int:
        """
        获取数据条数
        
        Returns:
            int: 数据条数
        """
        return len(self.data)
    
    def get_batch_data(self, batch_size: int = 10) -> List[List[Dict[str, Any]]]:
        """
        将数据分批处理
        
        Args:
            batch_size: 每批数据的大小
            
        Returns:
            List[List[Dict]]: 分批后的数据列表
        """
        if not self.data:
            return []
            
        batches = []
        for i in range(0, len(self.data), batch_size):
            batch = self.data[i:i + batch_size]
            batches.append(batch)
            
        logger.info(f"数据分为{len(batches)}批，每批最多{batch_size}条记录")
        return batches


def main():
    """测试函数"""
    csv_path = r"e:\WorkSpace\text2sql\example\test.csv"
    processor = CSVProcessor(csv_path)
    
    # 读取数据
    data = processor.read_csv()
    
    if data:
        print(f"成功读取{len(data)}条记录")
        print("前3条记录:")
        for i, record in enumerate(data[:3]):
            print(f"记录{i+1}:")
            print(f"  问题: {record['user_question'][:50]}...")
            print(f"  期望SQL: {record['expect_sql'][:50]}...")
            print(f"  实际SQL: {record['actual_sql'][:50]}...")
            print()
    else:
        print("读取数据失败")


if __name__ == "__main__":
    main()