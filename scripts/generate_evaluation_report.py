#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从数据库查询评估数据并生成HTML评估报告
整合数据查询和报告生成功能
"""

import os
import sys
import json
from datetime import datetime

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from scripts.query_evaluation_data import EvaluationDataQuery
from scripts.tools.evaluation_report_generator import EvaluationReportGenerator


class DatabaseEvaluationReportGenerator:
    """基于数据库的评估报告生成器"""
    
    def __init__(self):
        """初始化"""
        self.query_tool = EvaluationDataQuery()
        self.temp_json_file = None
    
    def generate_complete_report(self, output_dir: str = None) -> dict:
        """生成完整的评估报告"""
        if output_dir is None:
            output_dir = os.path.join(project_root, "reports")
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        print("🔍 开始从数据库查询评估数据...")
        
        # 1. 查询数据库并生成JSON数据
        temp_json_path = os.path.join(output_dir, "temp_evaluation_data.json")
        json_data_path = self.query_tool.generate_report_data(temp_json_path)
        
        if not json_data_path:
            print("❌ 数据查询失败")
            return None
        
        self.temp_json_file = json_data_path
        
        print("📊 开始生成HTML评估报告...")
        
        # 2. 使用JSON数据生成HTML报告
        try:
            report_generator = EvaluationReportGenerator(json_data_path)
            
            # 生成HTML报告
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            html_report_path = os.path.join(output_dir, f"evaluation_report_{timestamp}.html")
            
            report_generator.generate_html_report(html_report_path)
            
            # 生成最新报告的副本（方便访问）
            latest_report_path = os.path.join(output_dir, "latest_evaluation_report.html")
            import shutil
            shutil.copy2(html_report_path, latest_report_path)
            
            print(f"✅ HTML评估报告生成成功!")
            print(f"   主报告: {html_report_path}")
            print(f"   最新报告: {latest_report_path}")
            
            return {
                'json_data_path': json_data_path,
                'html_report_path': html_report_path,
                'latest_report_path': latest_report_path,
                'output_dir': output_dir
            }
            
        except Exception as e:
            print(f"❌ HTML报告生成失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def cleanup(self):
        """清理临时文件"""
        try:
            if self.temp_json_file and os.path.exists(self.temp_json_file):
                # 保留JSON文件，可能有用
                pass
            
            # 关闭数据库连接
            self.query_tool.close()
            
        except Exception as e:
            print(f"清理过程中发生错误: {e}")
    
    def print_summary(self, json_data_path: str):
        """打印评估摘要"""
        try:
            with open(json_data_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            summary = data['evaluation_summary']
            
            print("\n" + "="*60)
            print("📋 NL2SQL评估报告摘要")
            print("="*60)
            print(f"📊 总记录数: {summary['total_records']}")
            print(f"🎯 精确匹配率: {summary['exact_match_rate']:.2%} ({summary['exact_match_count']}/{summary['total_records']})")
            print(f"📈 平均结果集相似度: {summary['average_result_set_similarity']:.4f}")
            print(f"🏗️  平均结构相似度: {summary['average_structure_similarity']:.4f}")
            print(f"📝 平均内容相似度: {summary['average_content_similarity']:.4f}")
            print(f"🔧 平均SQL复杂度: {summary['average_sql_complexity']:.2f}")
            
            print("\n📊 相似度分布:")
            dist = summary['similarity_distribution']
            print(f"  🟢 高相似度 (≥0.8): {dist['high_similarity_count']} 条 ({dist['high_similarity_rate']:.1%})")
            print(f"  🟡 中等相似度 (0.5-0.8): {dist['medium_similarity_count']} 条 ({dist['medium_similarity_rate']:.1%})")
            print(f"  🔴 低相似度 (<0.5): {dist['low_similarity_count']} 条 ({dist['low_similarity_rate']:.1%})")
            
            # 质量评估
            avg_sim = summary['average_result_set_similarity']
            if avg_sim >= 0.8:
                quality = "优秀 🌟"
            elif avg_sim >= 0.6:
                quality = "良好 👍"
            elif avg_sim >= 0.4:
                quality = "一般 ⚠️"
            else:
                quality = "需改进 ❌"
            
            print(f"\n🏆 整体质量评估: {quality}")
            print("="*60)
            
        except Exception as e:
            print(f"打印摘要时发生错误: {e}")


def main():
    """主函数"""
    print("🚀 开始生成NL2SQL评估报告...")
    
    generator = DatabaseEvaluationReportGenerator()
    
    try:
        # 生成完整报告
        result = generator.generate_complete_report()
        
        if result:
            # 打印摘要
            generator.print_summary(result['json_data_path'])
            
            print(f"\n🎉 评估报告生成完成!")
            print(f"📁 输出目录: {result['output_dir']}")
            print(f"📄 JSON数据: {result['json_data_path']}")
            print(f"🌐 HTML报告: {result['html_report_path']}")
            print(f"🔗 最新报告: {result['latest_report_path']}")
            
            # 提示如何查看报告
            print(f"\n💡 提示:")
            print(f"   可以在浏览器中打开HTML报告查看详细结果")
            print(f"   报告文件: {result['latest_report_path']}")
            
        else:
            print("❌ 评估报告生成失败")
            return 1
    
    except Exception as e:
        print(f"❌ 生成过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    finally:
        generator.cleanup()
    
    return 0


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)