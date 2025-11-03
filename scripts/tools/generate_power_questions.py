#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成电力领域测量点相关问题并调用text2sql API获取SQL
"""

import os
import sys
import json
import requests
import psycopg2
import psycopg2.extras
import logging
from datetime import datetime
from typing import List, Dict, Any

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from config.database_config import DATABASE_CONFIG

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# API配置
API_URL = "http://10.32.155.115:8002/api/text2sql_2/generate"
API_HEADERS = {
    'Content-Type': 'application/json',
    'Authorization': 'Bearer fixed_access_token_123456'
}

class PowerQuestionGenerator:
    """电力领域问题生成器"""
    
    def __init__(self):
        """初始化数据库连接"""
        self.connection = None
        self.connect_to_database()
    
    def connect_to_database(self):
        """连接到数据库"""
        try:
            self.connection = psycopg2.connect(
                host=DATABASE_CONFIG['host'],
                port=DATABASE_CONFIG['port'],
                user=DATABASE_CONFIG['user'],
                password=DATABASE_CONFIG['password'],
                database=DATABASE_CONFIG['database']
            )
            logger.info(f"成功连接到数据库: {DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}")
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            sys.exit(1)
    
    def generate_power_questions(self) -> List[str]:
        """生成电力领域相关问题"""
        questions = [
            # 基础信息查询类
            "测量点80184521的客户名称是什么",
            "测量点80184521的安装地址在哪里",
            "测量点80184521的供电电压等级是多少",
            "测量点80184521的最大功率是多少",
            "测量点80184521属于哪个区域",
            
            # 用电量分析类
            "测量点80184521今年的总用电量是多少",
            "测量点80184521上个月的日均用电量是多少",
            "测量点80184521最近一周的用电量趋势如何",
            "测量点80184521今年用电量最高的月份是哪个月",
            "测量点80184521最近30天有多少天用电量为0",
            
            # 电压电流分析类
            "测量点80184521昨天的平均电压是多少",
            "测量点80184521本月的最高电压是多少",
            "测量点80184521最近一周的三相电流平衡情况如何",
            "测量点80184521今年电压最不稳定的日期是哪天",
            "测量点80184521最近一个月的功率因数平均值是多少",
            
            # 事件分析类
            "测量点80184521最近一个月发生了哪些事件",
            "测量点80184521今年发生事件最多的月份是哪个月",
            "测量点80184521最近半年发生的停电事件有多少次",
            "测量点80184521历史上发生频率最高的事件类型是什么",
            "测量点80184521最近一年的事件发生趋势如何",
            
            # 异常检测类
            "测量点80184521是否存在用电异常情况",
            "测量点80184521最近三个月是否有电压越限情况",
            "测量点80184521是否存在三相不平衡问题",
            "测量点80184521最近半年是否有功率因数过低的情况",
            "测量点80184521认为一个用户0用量的连续天数累计超过5天，即可能有窃电嫌疑，请问该用户2025年是否有窃电嫌疑",
            
            # 统计分析类
            "测量点80184521与同区域其他测量点相比用电量如何",
            "测量点80184521的用电模式属于什么类型",
            "测量点80184521的负荷特性分析",
            "测量点80184521的用电效率如何",
            "测量点80184521的电能质量评估结果如何",
            
            # 时间维度分析类
            "测量点80184521工作日和周末的用电差异",
            "测量点80184521夏季和冬季的用电对比",
            "测量点80184521峰谷用电时段分布",
            "测量点80184521节假日期间的用电特点",
            "测量点80184521不同季度的用电变化趋势"
        ]
        
        return questions
    
    def call_text2sql_api(self, question: str) -> Dict[str, Any]:
        """调用text2sql API获取SQL"""
        try:
            payload = {
                "userQuestion": question
            }
            
            response = requests.post(
                API_URL,
                headers=API_HEADERS,
                data=json.dumps(payload),
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"API调用成功: {question[:50]}...")
                
                # 从响应中提取SQL
                sql = ""
                if result.get('code') == 200 and result.get('data'):
                    sql = result['data'].get('sql', '')
                
                return {
                    'success': True,
                    'sql': sql,
                    'response': result
                }
            else:
                logger.error(f"API调用失败: {response.status_code} - {response.text}")
                return {
                    'success': False,
                    'error': f"HTTP {response.status_code}: {response.text}"
                }
                
        except Exception as e:
            logger.error(f"API调用异常: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def save_to_evaluation_records(self, question: str, expect_sql: str, api_response: Dict = None) -> bool:
        """保存问题和SQL到evaluation_records表"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO text2sql_evaluation_records 
                    (user_question, expect_sql, generated_sql, api_response, evaluation_status, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    question,
                    expect_sql,
                    expect_sql,  # generated_sql 也设置为相同的SQL
                    json.dumps(api_response) if api_response else None,
                    'pending',
                    datetime.now(),
                    datetime.now()
                ))
                
                self.connection.commit()
                logger.info(f"成功保存记录: {question[:50]}...")
                return True
                
        except Exception as e:
            logger.error(f"保存记录失败: {e}")
            self.connection.rollback()
            return False
    
    def process_questions(self, limit: int = None) -> Dict[str, Any]:
        """处理问题：生成问题 -> 调用API -> 保存结果"""
        questions = self.generate_power_questions()
        
        if limit:
            questions = questions[:limit]
        
        logger.info(f"开始处理 {len(questions)} 个问题...")
        
        results = {
            'total': len(questions),
            'success': 0,
            'failed': 0,
            'errors': []
        }
        
        batch_name = f"电力领域问题生成_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        for i, question in enumerate(questions, 1):
            logger.info(f"处理第 {i}/{len(questions)} 个问题: {question}")
            
            # 调用API获取SQL
            api_result = self.call_text2sql_api(question)
            
            if api_result['success']:
                expect_sql = api_result['sql']
                
                # 保存到数据库
                if self.save_to_evaluation_records(question, expect_sql, api_result['response']):
                    results['success'] += 1
                else:
                    results['failed'] += 1
                    results['errors'].append(f"保存失败: {question}")
            else:
                results['failed'] += 1
                results['errors'].append(f"API调用失败: {question} - {api_result['error']}")
        
        logger.info(f"处理完成! 成功: {results['success']}, 失败: {results['failed']}")
        return results
    
    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            logger.info("数据库连接已关闭")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='生成电力领域问题并调用text2sql API')
    parser.add_argument('--limit', type=int, help='限制处理的问题数量')
    parser.add_argument('--test-api', action='store_true', help='仅测试API调用，不保存到数据库')
    
    args = parser.parse_args()
    
    generator = PowerQuestionGenerator()
    
    try:
        if args.test_api:
            # 仅测试API调用
            test_question = "测量点80184521的客户名称是什么"
            logger.info(f"测试API调用: {test_question}")
            result = generator.call_text2sql_api(test_question)
            
            if result['success']:
                print(f"✅ API测试成功!")
                print(f"问题: {test_question}")
                print(f"生成的SQL: {result['sql']}")
                print(f"完整响应: {json.dumps(result['response'], ensure_ascii=False, indent=2)}")
            else:
                print(f"❌ API测试失败: {result['error']}")
        else:
            # 完整处理流程
            results = generator.process_questions(limit=args.limit)
            
            print(f"\n📊 处理结果:")
            print(f"  总问题数: {results['total']}")
            print(f"  成功处理: {results['success']}")
            print(f"  处理失败: {results['failed']}")
            
            if results['errors']:
                print(f"\n❌ 错误详情:")
                for error in results['errors'][:5]:  # 只显示前5个错误
                    print(f"  - {error}")
                if len(results['errors']) > 5:
                    print(f"  ... 还有 {len(results['errors']) - 5} 个错误")
    
    except Exception as e:
        print(f"❌ 执行过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        generator.close()


if __name__ == "__main__":
    main()