#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自动生成actual_sql脚本
调用Text2SQL API为additional_questions.csv中的问题生成SQL
"""

import csv
import json
import requests
import time
import os
from typing import List, Dict, Any

# API配置
TEXT2SQL_API = {
    'url': 'http://127.0.0.1:5000/api/generate-sql',
    'headers': {
        'Content-Type': 'application/json'
    }
}

def read_csv_file(file_path: str) -> List[Dict[str, str]]:
    """读取CSV文件"""
    records = []
    
    try:
        # 先尝试以二进制模式读取文件，检查BOM
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            
        # 检测编码
        if raw_data.startswith(b'\xef\xbb\xbf'):
            encoding = 'utf-8-sig'
        elif raw_data.startswith(b'\xff\xfe'):
            encoding = 'utf-16-le'
        elif raw_data.startswith(b'\xfe\xff'):
            encoding = 'utf-16-be'
        else:
            # 尝试不同编码
            encodings = ['utf-8', 'gbk', 'gb2312', 'latin1']
            encoding = None
            for enc in encodings:
                try:
                    raw_data.decode(enc)
                    encoding = enc
                    break
                except:
                    continue
            
            if not encoding:
                encoding = 'utf-8'
        
        print(f"检测到文件编码: {encoding}")
        
        # 使用检测到的编码读取文件
        with open(file_path, 'r', encoding=encoding) as f:
            reader = csv.DictReader(f)
            for row in reader:
                records.append(row)
        
        print(f"成功读取 {len(records)} 条记录")
        return records
        
    except Exception as e:
        print(f"读取CSV文件失败: {e}")
        return []

def call_text2sql_api(question: str) -> Dict[str, Any]:
    """调用Text2SQL API生成SQL"""
    try:
        response = requests.post(
            TEXT2SQL_API['url'],
            headers=TEXT2SQL_API['headers'],
            json={'userQuestion': question},
            timeout=60  # 增加超时时间到60秒
        )
        
        if response.status_code == 200:
            result = response.json()
            return {
                'success': result.get('success', False),
                'sql': result.get('sql', ''),
                'error': result.get('error', '')
            }
        else:
            return {
                'success': False,
                'sql': '',
                'error': f'HTTP错误: {response.status_code}'
            }
    except Exception as e:
        return {
            'success': False,
            'sql': '',
            'error': f'API调用失败: {str(e)}'
        }

def update_csv_with_actual_sql(input_file: str, output_file: str, records: List[Dict[str, str]]):
    """更新CSV文件，添加actual_sql"""
    try:
        with open(output_file, 'w', encoding='utf-8', newline='') as f:
            fieldnames = ['user_question', 'expect_sql', 'actual_sql']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for record in records:
                writer.writerow(record)
        
        print(f"成功更新CSV文件: {output_file}")
    except Exception as e:
        print(f"更新CSV文件失败: {e}")

def main():
    """主函数"""
    input_file = r'e:\WorkSpace\text2sql\examples\additional_questions_clean.csv'
    output_file = r'e:\WorkSpace\text2sql\examples\additional_questions_with_actual.csv'
    
    print("开始生成actual_sql...")
    print(f"输入文件: {input_file}")
    print(f"输出文件: {output_file}")
    print("-" * 60)
    
    # 读取CSV文件
    records = read_csv_file(input_file)
    if not records:
        print("没有找到记录，退出")
        return
    
    # 为每个问题生成actual_sql
    success_count = 0
    failed_count = 0
    
    for i, record in enumerate(records, 1):
        question = record['user_question']
        print(f"\n[{i}/{len(records)}] 处理问题: {question[:50]}...")
        
        # 调用API生成SQL
        api_result = call_text2sql_api(question)
        
        if api_result['success']:
            record['actual_sql'] = api_result['sql']
            success_count += 1
            print(f"✓ 成功生成SQL: {api_result['sql'][:100]}...")
        else:
            record['actual_sql'] = f"生成失败: {api_result['error']}"
            failed_count += 1
            print(f"✗ 生成失败: {api_result['error']}")
        
        # 添加延迟避免API过载
        time.sleep(1)
    
    # 保存结果
    update_csv_with_actual_sql(input_file, output_file, records)
    
    print("\n" + "=" * 60)
    print("处理完成!")
    print(f"总记录数: {len(records)}")
    print(f"成功生成: {success_count}")
    print(f"生成失败: {failed_count}")
    print(f"成功率: {success_count/len(records)*100:.1f}%")
    print(f"输出文件: {output_file}")

if __name__ == "__main__":
    main()