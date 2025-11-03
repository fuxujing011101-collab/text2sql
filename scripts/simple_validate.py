#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单验证CSV文件
"""

import csv
import os

def simple_validate():
    """简单验证CSV文件"""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    csv_file = os.path.join(base_dir, 'examples', 'test_merged_clean.csv')
    
    print(f"验证文件: {csv_file}")
    
    try:
        with open(csv_file, 'r', encoding='utf-8', newline='') as f:
            reader = csv.DictReader(f)
            
            # 检查字段名
            print(f"字段名: {reader.fieldnames}")
            
            # 统计行数
            rows = list(reader)
            print(f"数据行数: {len(rows)}")
            
            # 检查前几行
            print("\n前3行数据:")
            for i, row in enumerate(rows[:3], 1):
                print(f"第{i}行:")
                print(f"  问题: {row['user_question'][:50]}...")
                print(f"  期望SQL: {row['expect_sql'][:50]}...")
                print(f"  实际SQL: {row['actual_sql'][:50]}...")
                print()
            
            # 检查最后几行
            print("最后3行数据:")
            for i, row in enumerate(rows[-3:], len(rows)-2):
                print(f"第{i}行:")
                print(f"  问题: {row['user_question'][:50]}...")
                print(f"  期望SQL: {row['expect_sql'][:50]}...")
                print(f"  实际SQL: {row['actual_sql'][:50]}...")
                print()
            
            print("✅ 文件验证完成")
            return True
            
    except Exception as e:
        print(f"验证失败: {e}")
        return False

if __name__ == "__main__":
    simple_validate()