#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证合并后的CSV文件格式和内容
"""

import csv
import os
import sys

def validate_csv_file(file_path):
    """验证CSV文件格式和内容"""
    print(f"验证文件: {file_path}")
    
    if not os.path.exists(file_path):
        print(f"文件不存在: {file_path}")
        return False
    
    # 尝试不同编码读取文件
    encodings = ['utf-8', 'gbk', 'gb2312', 'utf-8-sig', 'latin1']
    
    for encoding in encodings:
        try:
            with open(file_path, 'r', encoding=encoding, newline='') as f:
                reader = csv.DictReader(f)
                
                # 检查字段名
                expected_fields = ['user_question', 'expect_sql', 'actual_sql']
                actual_fields = reader.fieldnames
                
                print(f"使用编码: {encoding}")
                print(f"期望字段: {expected_fields}")
                print(f"实际字段: {actual_fields}")
                
                if actual_fields != expected_fields:
                    print("❌ 字段名不匹配")
                    return False
                else:
                    print("✅ 字段名匹配")
                
                # 统计行数和检查内容
                rows = []
                for row in reader:
                    # 过滤掉None键
                    filtered_row = {k: v for k, v in row.items() if k is not None}
                    rows.append(filtered_row)
                
                total_rows = len(rows)
                print(f"总行数: {total_rows}")
                
                # 检查每行的完整性
                complete_rows = 0
                incomplete_rows = 0
                empty_actual_sql = 0
                
                for i, row in enumerate(rows, 1):
                    if all(row.values()):  # 所有字段都有值
                        complete_rows += 1
                    else:
                        incomplete_rows += 1
                        print(f"第{i}行数据不完整: {row}")
                    
                    if not row.get('actual_sql', '').strip():
                        empty_actual_sql += 1
                
                print(f"完整行数: {complete_rows}")
                print(f"不完整行数: {incomplete_rows}")
                print(f"actual_sql为空的行数: {empty_actual_sql}")
                
                # 检查SQL语句格式
                sql_issues = 0
                for i, row in enumerate(rows, 1):
                    expect_sql = row.get('expect_sql', '').strip()
                    actual_sql = row.get('actual_sql', '').strip()
                    
                    if expect_sql and not expect_sql.upper().startswith('SELECT'):
                        print(f"第{i}行expect_sql不是SELECT语句: {expect_sql[:50]}...")
                        sql_issues += 1
                    
                    if actual_sql and not actual_sql.upper().startswith('SELECT'):
                        print(f"第{i}行actual_sql不是SELECT语句: {actual_sql[:50]}...")
                        sql_issues += 1
                
                print(f"SQL格式问题数: {sql_issues}")
                
                # 总结
                if incomplete_rows == 0 and sql_issues == 0:
                    print("✅ CSV文件验证通过")
                    return True
                else:
                    print("❌ CSV文件验证失败")
                    return False
                    
        except UnicodeDecodeError:
            continue
        except Exception as e:
            print(f"使用 {encoding} 编码验证文件时出错: {e}")
            continue
    
    print("无法使用任何编码读取文件")
    return False

def main():
    """主函数"""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    merged_file = os.path.join(base_dir, 'examples', 'test_merged_clean.csv')
    
    success = validate_csv_file(merged_file)
    
    if success:
        print("\n🎉 CSV文件验证成功！文件格式和内容都正确。")
        sys.exit(0)
    else:
        print("\n❌ CSV文件验证失败！请检查文件格式和内容。")
        sys.exit(1)

if __name__ == "__main__":
    main()