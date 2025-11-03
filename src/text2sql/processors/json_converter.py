# -*- coding: utf-8 -*-
"""
CSV到JSON转换工具
将text2sql格式的CSV文件转换为JSON格式
"""

import pandas as pd
import json
import os
from typing import List, Dict, Any

def csv_to_json(csv_file_path: str, json_file_path: str, encoding: str = 'utf-8') -> bool:
    """
    将CSV文件转换为JSON格式
    
    Args:
        csv_file_path: CSV文件路径
        json_file_path: 输出JSON文件路径
        encoding: 文件编码，默认utf-8
        
    Returns:
        bool: 转换是否成功
    """
    try:
        # 尝试多种编码读取CSV文件
        encodings = [encoding, 'utf-8', 'gbk', 'gb2312', 'utf-8-sig']
        df = None
        
        for enc in encodings:
            try:
                df = pd.read_csv(csv_file_path, encoding=enc)
                print(f"成功使用 {enc} 编码读取CSV文件")
                break
            except UnicodeDecodeError:
                continue
        
        if df is None:
            print("错误：无法使用常见编码读取CSV文件")
            return False
        
        print(f"CSV文件包含 {len(df)} 行数据")
        print(f"列名: {list(df.columns)}")
        
        # 转换为JSON格式
        json_data = []
        
        for index, row in df.iterrows():
            # 基本格式
            item = {
                "question": str(row['user_question']).strip(),
                "query": str(row['expect_sql']).strip()
            }
            
            # 如果有db_id列，添加到JSON中
            if 'db_id' in df.columns:
                item["db_id"] = str(row['db_id']).strip()
            else:
                # 默认db_id
                item["db_id"] = "default_db"
            
            # 添加查询分词（简单分词）
            query_tokens = item["query"].replace(',', ' , ').replace('(', ' ( ').replace(')', ' ) ').split()
            item["query_toks"] = query_tokens
            item["query_toks_no_value"] = [token.lower() for token in query_tokens]
            
            # 添加问题分词
            question_tokens = item["question"].replace('?', ' ? ').replace('？', ' ？ ').split()
            item["question_toks"] = question_tokens
            
            json_data.append(item)
        
        # 确保输出目录存在
        os.makedirs(os.path.dirname(json_file_path), exist_ok=True)
        
        # 写入JSON文件
        with open(json_file_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)
        
        print(f"成功转换 {len(json_data)} 条记录到 {json_file_path}")
        return True
        
    except Exception as e:
        print(f"转换过程中发生错误: {e}")
        return False

def main():
    """主函数"""
    csv_file = "example/test_old.csv"
    json_file = "example/test.json"
    
    print("=" * 60)
    print("CSV到JSON转换工具")
    print("=" * 60)
    
    if not os.path.exists(csv_file):
        print(f"错误：CSV文件不存在: {csv_file}")
        return
    
    print(f"输入文件: {csv_file}")
    print(f"输出文件: {json_file}")
    print()
    
    success = csv_to_json(csv_file, json_file)
    
    if success:
        print("✓ 转换成功完成！")
        
        # 验证生成的JSON文件
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"✓ JSON文件验证成功，包含 {len(data)} 条记录")
            
            # 显示第一条记录作为示例
            if data:
                print("\n第一条记录示例:")
                print(json.dumps(data[0], ensure_ascii=False, indent=2))
        except Exception as e:
            print(f"✗ JSON文件验证失败: {e}")
    else:
        print("✗ 转换失败")
    
    print("=" * 60)

if __name__ == "__main__":
    main()