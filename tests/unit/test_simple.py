# -*- coding: utf-8 -*-
"""
简单测试脚本，验证评估系统的基本功能
"""

from src.text2sql.evaluators.exact_match_evaluator import ExactMatchEvaluator
import pandas as pd
import os

def test_exact_match():
    """测试精确匹配功能"""
    print("测试精确匹配功能...")
    
    evaluator = ExactMatchEvaluator(case_sensitive=False, normalize_whitespace=True)
    
    # 测试数据
    test_cases = [
        {
            'predicted': 'SELECT * FROM users WHERE id = 1',
            'expected': 'SELECT * FROM users WHERE id = 1',
            'should_match': True
        },
        {
            'predicted': 'select * from users where id=1',
            'expected': 'SELECT * FROM users WHERE id = 1',
            'should_match': True
        },
        {
            'predicted': 'SELECT name FROM users WHERE id = 1',
            'expected': 'SELECT * FROM users WHERE id = 1',
            'should_match': False
        },
        {
            'predicted': 'SELECT freeze_date, collect_time, active_energy_import_interval AS active_energy_import_daily FROM dwd_fact_daily WHERE meter_pnt_id = 80184521   AND freeze_date >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH) ORDER BY collect_time DESC',
            'expected': 'SELECT freeze_date, active_energy_import_interval AS active_energy_import_daily FROM dwd_fact_daily WHERE meter_pnt_id = 80184521 AND freeze_date >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH) ORDER BY freeze_date DESC',
            'should_match': False
        }
    ]
    
    correct_count = 0
    for i, case in enumerate(test_cases, 1):
        result = evaluator.exact_match(case['predicted'], case['expected'])
        is_correct = result == case['should_match']
        
        print(f"测试用例 {i}: {'✓' if is_correct else '✗'}")
        print(f"  预测SQL: {case['predicted'][:50]}...")
        print(f"  期望SQL: {case['expected'][:50]}...")
        print(f"  匹配结果: {result}, 期望: {case['should_match']}")
        
        if not result and not case['should_match']:
            details = evaluator.get_mismatch_details(case['predicted'], case['expected'])
            print(f"  不匹配原因: 仅在预测中: {len(details['only_in_predicted'])} 项, 仅在期望中: {len(details['only_in_expected'])} 项")
            print(f"  不匹配原因: 仅在预测中细节: {details['only_in_predicted']} 项, 仅在期望中细节: {details['only_in_expected']} 项")

        if is_correct:
            correct_count += 1
        print()
    
    print(f"精确匹配测试结果: {correct_count}/{len(test_cases)} 通过")
    return correct_count == len(test_cases)

def test_csv_creation():
    """测试创建正确格式的CSV文件"""
    print("创建测试CSV文件...")
    
    # 创建测试数据
    data = {
        'user_question': [
            '测量点80184521最近三个月日结正向有功用量数据是多少',
            '查询用户ID为1的信息',
            '获取所有产品列表'
        ],
        'expect_sql': [
            'SELECT freeze_date, active_energy_import_interval AS active_energy_import_daily FROM dwd_fact_daily WHERE meter_pnt_id = 80184521 AND freeze_date >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH) ORDER BY freeze_date DESC',
            'SELECT * FROM users WHERE id = 1',
            'SELECT * FROM products'
        ],
        'actual_sql': [
            'SELECT freeze_date, collect_time, active_energy_import_interval AS active_energy_import_daily FROM dwd_fact_daily WHERE meter_pnt_id = 80184521 AND freeze_date >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH) ORDER BY collect_time DESC',
            'SELECT * FROM users WHERE id = 1',
            'SELECT name, price FROM products'
        ]
    }
    
    df = pd.DataFrame(data)
    
    # 确保目录存在
    os.makedirs('example', exist_ok=True)
    
    # 保存为UTF-8编码的CSV文件
    csv_path = 'example/test_clean.csv'
    df.to_csv(csv_path, index=False, encoding='utf-8')
    
    print(f"测试CSV文件已创建: {csv_path}")
    
    # 验证文件可以正确读取
    try:
        df_read = pd.read_csv(csv_path, encoding='utf-8')
        print(f"CSV文件验证成功，包含 {len(df_read)} 行数据")
        return True
    except Exception as e:
        print(f"CSV文件验证失败: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 60)
    print("Text2SQL评估系统基本功能测试")
    print("=" * 60)
    
    # 测试精确匹配
    em_success = test_exact_match()
    
    print("-" * 60)
    
    # 测试CSV创建
    csv_success = test_csv_creation()
    
    print("-" * 60)
    
    if em_success and csv_success:
        print("✓ 所有基本功能测试通过！")
        print("现在可以尝试运行完整的评估系统:")
        print("  python text2sql_evaluator.py")
    else:
        print("✗ 部分测试失败，请检查错误信息")
    
    print("=" * 60)

if __name__ == "__main__":
    main()