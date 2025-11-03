#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NL2SQL评估框架演示脚本
演示如何使用评估框架从数据库读取记录并存储评估结果
"""

import os
import sys
import json
import logging
from typing import Dict, Any, List

# 添加项目根目录到Python路径
import sys
import os
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

from src.text2sql.core.evaluation_framework import NL2SQLEvaluationFramework
from src.text2sql.evaluators.exact_match_evaluator import ExactMatchEvaluator
from src.text2sql.evaluators.execution_accuracy_evaluator import ExecutionAccuracyEvaluator
from src.text2sql.core.database_manager import DatabaseManager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('evaluation_demo.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def create_sample_data():
    """创建示例评估数据"""
    sample_data = [
        {
            "id": "demo_001",
            "question": "查询所有用户的姓名和邮箱",
            "expected_sql": "SELECT name, email FROM users;",
            "actual_sql": "SELECT name, email FROM users;",
            "generated_sql": "SELECT name, email FROM users;"
        },
        {
            "id": "demo_002", 
            "question": "统计每个部门的员工数量",
            "expected_sql": "SELECT department, COUNT(*) as count FROM employees GROUP BY department;",
            "actual_sql": "SELECT department, COUNT(*) FROM employees GROUP BY department;",
            "generated_sql": "SELECT dept, COUNT(*) as employee_count FROM employees GROUP BY dept;"
        },
        {
            "id": "demo_003",
            "question": "查找工资大于5000的员工",
            "expected_sql": "SELECT * FROM employees WHERE salary > 5000;",
            "actual_sql": "SELECT * FROM employees WHERE salary > 5000;", 
            "generated_sql": "SELECT * FROM employees WHERE salary >= 5000;"
        }
    ]
    return sample_data

def setup_database_manager():
    """设置数据库管理器"""
    try:
        # 数据库配置 - 请根据实际情况修改
        db_config = {
            'host': '10.32.233.18',
            'port': 15432,
            'user': 'pgvector',
            'password': 'pgvector',  # 请修改为实际密码
            'database': 'agent_dev',
            'charset': 'utf8mb4'
        }
        
        db_manager = DatabaseManager(db_config)
        
        # 测试连接
        if db_manager.connect():
            logger.info("数据库连接成功")
            db_manager.disconnect()
            return db_manager
        else:
            logger.error("数据库连接失败")
            return None
            
    except Exception as e:
        logger.error(f"设置数据库管理器失败: {e}")
        return None

def demo_evaluation_with_sample_data():
    """使用示例数据演示评估流程"""
    logger.info("=== 开始演示评估流程（使用示例数据） ===")
    
    try:
        # 1. 设置数据库管理器
        db_manager = setup_database_manager()
        
        # 2. 创建评估框架
        framework = NL2SQLEvaluationFramework(db_manager=db_manager)
        
        # 3. 添加评估器
        exact_match_evaluator = ExactMatchEvaluator(
            case_sensitive=False,
            normalize_whitespace=True
        )
        framework.add_evaluator(exact_match_evaluator)
        
        execution_accuracy_evaluator = ExecutionAccuracyEvaluator(
            db_config={
                'host': 'localhost',
                'port': 3306,
                'user': 'root',
                'password': 'password',
                'database': 'test_db',
                'charset': 'utf8mb4'
            }
        )
        framework.add_evaluator(execution_accuracy_evaluator)
        
        # 4. 创建示例数据
        sample_data = create_sample_data()
        
        # 5. 执行评估
        logger.info(f"开始评估 {len(sample_data)} 条记录")
        
        results = framework.evaluate_dataset(
            sample_data,
            batch_name="演示批次_示例数据",
            save_to_db=(db_manager is not None)
        )
        
        # 6. 显示结果
        print("\n=== 评估结果汇总 ===")
        print(f"总样本数: {results['total_samples']}")
        print(f"成功评估: {results['successful_evaluations']}")
        print(f"失败评估: {results['failed_evaluations']}")
        print(f"成功率: {results['success_rate']:.2%}")
        
        print("\n=== 评估器统计 ===")
        for eval_name, stats in results['evaluator_stats'].items():
            print(f"\n{eval_name}:")
            print(f"  平均分数: {stats['average_score']:.4f}")
            print(f"  最高分数: {stats['max_score']:.4f}")
            print(f"  最低分数: {stats['min_score']:.4f}")
            print(f"  成功评估数: {stats['successful_evaluations']}")
        
        # 7. 保存结果到文件
        output_file = "evaluation_demo_results.json"
        framework.save_results(results, output_file)
        logger.info(f"评估结果已保存到: {output_file}")
        
        return results
        
    except Exception as e:
        logger.error(f"演示评估流程失败: {e}")
        return None

def demo_database_operations():
    """演示数据库操作功能"""
    logger.info("=== 开始演示数据库操作 ===")
    
    try:
        # 设置数据库管理器
        db_manager = setup_database_manager()
        if not db_manager:
            logger.warning("数据库管理器未设置，跳过数据库操作演示")
            return
        
        # 创建评估框架
        framework = NL2SQLEvaluationFramework(db_manager=db_manager)
        
        # 1. 查询批次汇总
        print("\n=== 最近的评估批次 ===")
        batch_summaries = framework.get_batch_summary(limit=5)
        
        if batch_summaries:
            for batch in batch_summaries:
                print(f"\n批次ID: {batch['batch_id']}")
                print(f"批次名称: {batch['batch_name']}")
                print(f"总样本数: {batch['total_samples']}")
                print(f"完成样本数: {batch['completed_samples']}")
                print(f"平均综合分数: {batch['avg_scores']['overall']:.4f}")
                print(f"状态: {batch['status']}")
                print(f"创建时间: {batch['created_at']}")
        else:
            print("暂无评估批次记录")
        
        # 2. 查询评估结果
        print("\n=== 最佳评估结果 (Top 5) ===")
        top_results = framework.query_evaluation_results(
            limit=5,
            min_score=0.5
        )
        
        if top_results:
            for i, result in enumerate(top_results, 1):
                print(f"\n#{i} 评估ID: {result['evaluation_id']}")
                print(f"问题: {result['question']}")
                print(f"综合分数: {result['scores']['overall']:.4f}")
                print(f"精确匹配: {result['scores']['exact_match']:.4f}")
                print(f"执行准确性: {result['scores']['execution_accuracy']:.4f}")
                print(f"创建时间: {result['created_at']}")
        else:
            print("暂无符合条件的评估结果")
            
    except Exception as e:
        logger.error(f"数据库操作演示失败: {e}")

def demo_load_from_database():
    """演示从数据库加载数据进行评估"""
    logger.info("=== 开始演示从数据库加载数据 ===")
    
    try:
        # 设置数据库管理器
        db_manager = setup_database_manager()
        if not db_manager:
            logger.warning("数据库管理器未设置，跳过数据库加载演示")
            return
        
        # 创建评估框架
        framework = NL2SQLEvaluationFramework(db_manager=db_manager)
        
        # 尝试从数据库加载数据
        logger.info("尝试从数据库加载评估记录...")
        
        data = framework.load_data_from_database(
            limit=10,
            status_filter='pending'
        )
        
        if data:
            logger.info(f"成功从数据库加载 {len(data)} 条记录")
            
            # 显示加载的数据示例
            print(f"\n=== 加载的数据示例 (前3条) ===")
            for i, item in enumerate(data[:3], 1):
                print(f"\n记录 #{i}:")
                print(f"ID: {item.get('id', 'N/A')}")
                print(f"问题: {item['question'][:100]}...")
                print(f"期望SQL: {item['expected_sql'][:100]}...")
            
            # 可以选择对加载的数据进行评估
            # results = framework.evaluate_dataset(data, batch_name="数据库加载批次")
            
        else:
            logger.info("数据库中暂无待评估记录")
            
    except Exception as e:
        logger.error(f"从数据库加载数据失败: {e}")

def main():
    """主函数"""
    print("NL2SQL评估框架演示")
    print("=" * 50)
    
    try:
        # 1. 使用示例数据演示评估流程
        demo_evaluation_with_sample_data()
        
        # 2. 演示数据库操作
        demo_database_operations()
        
        # 3. 演示从数据库加载数据
        demo_load_from_database()
        
        print("\n" + "=" * 50)
        print("演示完成！")
        
    except KeyboardInterrupt:
        print("\n演示被用户中断")
    except Exception as e:
        logger.error(f"演示过程中发生错误: {e}")
        print(f"演示失败: {e}")

if __name__ == "__main__":
    main()