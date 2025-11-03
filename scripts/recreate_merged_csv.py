#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
重新创建干净的合并CSV文件
"""

import csv
import os
import sys

def read_csv_with_encoding(file_path):
    """尝试用不同编码读取CSV文件"""
    encodings = ['utf-8', 'gbk', 'gb2312', 'utf-8-sig', 'latin1']
    
    for encoding in encodings:
        try:
            with open(file_path, 'r', encoding=encoding, newline='') as f:
                reader = csv.DictReader(f)
                rows = []
                for row in reader:
                    # 过滤掉None键
                    filtered_row = {k: v for k, v in row.items() if k is not None}
                    rows.append(filtered_row)
                print(f"成功使用 {encoding} 编码读取文件 {file_path}，共 {len(rows)} 行数据")
                return rows
        except UnicodeDecodeError:
            continue
        except Exception as e:
            print(f"使用 {encoding} 编码读取文件时出错: {e}")
            continue
    
    print(f"无法读取文件 {file_path}，尝试了所有编码")
    return []

def recreate_merged_csv():
    """重新创建合并的CSV文件"""
    # 文件路径
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    original_file = os.path.join(base_dir, 'examples', 'test_old.csv')
    additional_file = os.path.join(base_dir, 'examples', 'additional_questions_with_actual.csv')
    output_file = os.path.join(base_dir, 'examples', 'test_merged_clean.csv')
    
    print(f"原始文件: {original_file}")
    print(f"附加文件: {additional_file}")
    print(f"输出文件: {output_file}")
    
    # 检查文件是否存在
    if not os.path.exists(original_file):
        print(f"原始文件不存在: {original_file}")
        return False
    
    if not os.path.exists(additional_file):
        print(f"附加文件不存在: {additional_file}")
        return False
    
    # 读取原始文件
    print("读取原始test.csv文件...")
    original_rows = read_csv_with_encoding(original_file)
    if not original_rows:
        return False
    
    # 读取附加文件
    print("读取additional_questions_with_actual.csv文件...")
    additional_rows = read_csv_with_encoding(additional_file)
    if not additional_rows:
        return False
    
    # 确保字段一致
    expected_fields = ['user_question', 'expect_sql', 'actual_sql']
    
    # 清理和标准化数据
    clean_original_rows = []
    for row in original_rows:
        clean_row = {}
        for field in expected_fields:
            clean_row[field] = row.get(field, '').strip()
        clean_original_rows.append(clean_row)
    
    clean_additional_rows = []
    for row in additional_rows:
        clean_row = {}
        for field in expected_fields:
            clean_row[field] = row.get(field, '').strip()
        clean_additional_rows.append(clean_row)
    
    # 合并数据
    print("合并数据...")
    all_rows = clean_original_rows + clean_additional_rows
    
    # 写入合并后的文件
    print(f"写入合并后的文件: {output_file}")
    try:
        with open(output_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=expected_fields)
            writer.writeheader()
            writer.writerows(all_rows)
        
        print(f"合并完成！")
        print(f"原始文件行数: {len(clean_original_rows)}")
        print(f"附加文件行数: {len(clean_additional_rows)}")
        print(f"合并后总行数: {len(all_rows)}")
        print(f"输出文件: {output_file}")
        
        return True
        
    except Exception as e:
        print(f"写入文件时出错: {e}")
        return False

if __name__ == "__main__":
    success = recreate_merged_csv()
    if success:
        print("CSV文件重新创建成功！")
        sys.exit(0)
    else:
        print("CSV文件重新创建失败！")
        sys.exit(1)