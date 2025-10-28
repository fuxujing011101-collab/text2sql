# -*- coding: utf-8 -*-
"""
Text2SQL评估系统演示脚本
展示如何使用评估系统进行单个样本和批量评估
"""

from text2sql_evaluator import Text2SQLEvaluator
from src.text2sql.evaluators.exact_match_evaluator import ExactMatchEvaluator
from src.text2sql.evaluators.execution_accuracy_evaluator import ExecutionAccuracyEvaluator


def demo_exact_match():
    """演示精确匹配评估"""
    print("=" * 60)
    print("精确匹配(EM)评估演示")
    print("=" * 60)
    
    evaluator = ExactMatchEvaluator(case_sensitive=False, normalize_whitespace=True)
    
    # 测试用例
    test_cases = [
        {
            'predicted': 'SELECT * FROM users WHERE id = 1',
            'expected': 'SELECT * FROM users WHERE id = 1',
            'description': '完全匹配'
        },
        {
            'predicted': 'select * from users where id=1',
            'expected': 'SELECT * FROM users WHERE id = 1',
            'description': '大小写和空格差异'
        },
        {
            'predicted': 'SELECT name FROM users WHERE id = 1',
            'expected': 'SELECT * FROM users WHERE id = 1',
            'description': '字段不匹配'
        }
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}: {case['description']}")
        print(f"预测SQL: {case['predicted']}")
        print(f"期望SQL: {case['expected']}")
        
        result = evaluator.exact_match(case['predicted'], case['expected'])
        print(f"匹配结果: {'✓' if result else '✗'}")
        
        if not result:
            details = evaluator.get_mismatch_details(case['predicted'], case['expected'])
            print(f"标准化预测: {details['normalized_predicted']}")
            print(f"标准化期望: {details['normalized_expected']}")


def demo_execution_accuracy():
    """演示执行准确性评估"""
    print("\n" + "=" * 60)
    print("执行准确性(EX)评估演示")
    print("=" * 60)
    
    evaluator = ExecutionAccuracyEvaluator()
    
    # 注意：这里使用简单的查询作为演示
    # 实际使用时需要确保数据库中有相应的表和数据
    test_cases = [
        {
            'predicted': 'SELECT 1 as test_col',
            'expected': 'SELECT 1 as test_col',
            'description': '简单查询匹配'
        },
        {
            'predicted': 'SELECT 1 as col1, 2 as col2',
            'expected': 'SELECT 2 as col2, 1 as col1',
            'description': '列顺序不同但结果相同'
        }
    ]
    
    print("注意：执行准确性评估需要数据库连接")
    print("如果数据库连接失败，将显示连接错误信息")
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}: {case['description']}")
        print(f"预测SQL: {case['predicted']}")
        print(f"期望SQL: {case['expected']}")
        
        try:
            result = evaluator.execution_accuracy(case['predicted'], case['expected'])
            print(f"执行匹配: {'✓' if result['execution_match'] else '✗'}")
            
            if result['expected_success'] and result['predicted_success']:
                print("两个查询都执行成功")
            else:
                if result['expected_error']:
                    print(f"期望SQL错误: {result['expected_error']}")
                if result['predicted_error']:
                    print(f"预测SQL错误: {result['predicted_error']}")
                    
        except Exception as e:
            print(f"评估过程中发生错误: {e}")


def demo_comprehensive_evaluation():
    """演示综合评估"""
    print("\n" + "=" * 60)
    print("综合评估演示")
    print("=" * 60)
    
    try:
        evaluator = Text2SQLEvaluator()
        
        # 单个样本评估
        print("单个样本评估:")
        result = evaluator.evaluate_single(
            predicted_sql="SELECT freeze_date, collect_time, active_energy_import_interval AS active_energy_import_daily FROM dwd_fact_daily WHERE meter_pnt_id = 80184521 AND freeze_date >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH) ORDER BY collect_time DESC",
            expected_sql="SELECT freeze_date, active_energy_import_interval AS active_energy_import_daily FROM dwd_fact_daily WHERE meter_pnt_id = 80184521 AND freeze_date >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH) ORDER BY freeze_date DESC",
            question="测量点80184521最近三个月日结正向有功用量数据是多少"
        )
        
        print(f"问题: {result['question']}")
        print(f"精确匹配: {'✓' if result['exact_match'] else '✗'}")
        
        if 'execution_accuracy' in result:
            ex_result = result['execution_accuracy']
            if 'execution_match' in ex_result:
                print(f"执行准确性: {'✓' if ex_result['execution_match'] else '✗'}")
            else:
                print(f"执行准确性: 评估失败 - {ex_result.get('error', '未知错误')}")
        
        # 批量评估（如果CSV文件存在）
        print("\n批量评估:")
        try:
            batch_results = evaluator.evaluate_batch()
            summary = batch_results['summary']
            
            print(f"总样本数: {summary['total_count']}")
            print(f"精确匹配准确率: {summary['exact_match']['accuracy']:.4f}")
            print(f"执行准确性准确率: {summary['execution_accuracy']['accuracy']:.4f}")
            print(f"双重正确准确率: {summary['both_correct']['accuracy']:.4f}")
            
            # 生成报告
            report_files = evaluator.generate_report(batch_results)
            print(f"\n报告已生成:")
            for report_type, file_path in report_files.items():
                print(f"  {report_type}: {file_path}")
                
        except FileNotFoundError as e:
            print(f"批量评估跳过: {e}")
        except Exception as e:
            print(f"批量评估失败: {e}")
            
    except Exception as e:
        print(f"综合评估演示失败: {e}")


def main():
    """主演示函数"""
    print("Text2SQL评估系统演示")
    print("本演示将展示系统的各项功能")
    
    # 精确匹配演示
    demo_exact_match()
    
    # 执行准确性演示
    demo_execution_accuracy()
    
    # 综合评估演示
    demo_comprehensive_evaluation()
    
    print("\n" + "=" * 60)
    print("演示完成！")
    print("=" * 60)
    print("使用说明:")
    print("1. 确保数据库连接配置正确")
    print("2. 准备符合格式的CSV测试数据")
    print("3. 运行 python text2sql_evaluator.py 进行完整评估")
    print("4. 查看生成的报告文件了解详细结果")


if __name__ == "__main__":
    main()