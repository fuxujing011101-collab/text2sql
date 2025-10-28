# -*- coding: utf-8 -*-
"""
测试manager.cmd执行功能
"""

import requests
import json
import time

def test_save_with_manager_execution():
    """测试保存记录时是否会执行manager.cmd"""
    
    # 测试数据
    test_data = {
        'user_question': '测试问题：测量点12345的用量数据',
        'actual_sql': 'SELECT * FROM test_table WHERE id = 12345',
        'expect_sql': 'SELECT * FROM test_table WHERE id = 12345 ORDER BY date DESC'
    }
    
    print("=" * 60)
    print("测试保存记录并执行manager.cmd")
    print("=" * 60)
    
    try:
        # 发送保存请求
        response = requests.post(
            'http://localhost:5001/api/save-record',
            headers={'Content-Type': 'application/json'},
            json=test_data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                print("✓ 保存记录成功")
                print(f"  消息: {result.get('message', '')}")
                print(f"  总记录数: {result.get('total_records', 0)}")
                print("\n注意：manager.cmd应该在后台执行")
                print("请检查服务器控制台输出以确认manager.cmd是否被执行")
            else:
                print("✗ 保存记录失败")
                print(f"  错误: {result.get('error', '未知错误')}")
        else:
            print(f"✗ HTTP请求失败: {response.status_code}")
            print(f"  响应: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("✗ 连接失败：请确保服务器正在运行 (http://localhost:5001)")
    except requests.exceptions.Timeout:
        print("✗ 请求超时")
    except Exception as e:
        print(f"✗ 测试失败: {e}")
    
    print("=" * 60)

if __name__ == "__main__":
    test_save_with_manager_execution()