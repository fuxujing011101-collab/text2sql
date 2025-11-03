#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Text2SQL CLI工具
提供命令行接口进行评估和管理
"""

import click
import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.text2sql.core.evaluation_framework import NL2SQLEvaluationFramework
from src.text2sql.evaluators.exact_match_evaluator import ExactMatchEvaluator
from src.text2sql.evaluators.execution_accuracy_evaluator import ExecutionAccuracyEvaluator
from src.text2sql.core.database_manager import DatabaseManager
from src.text2sql.processors.csv_processor import CSVProcessor


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """Text2SQL评估框架命令行工具"""
    pass


@cli.command()
@click.option('--input-file', '-i', required=True, help='输入CSV文件路径')
@click.option('--output-dir', '-o', default='./reports', help='输出目录')
@click.option('--batch-name', '-b', help='评估批次名称')
@click.option('--evaluators', '-e', multiple=True, 
              type=click.Choice(['exact_match', 'execution_accuracy']),
              default=['exact_match', 'execution_accuracy'],
              help='选择评估器')
def evaluate(input_file, output_dir, batch_name, evaluators):
    """运行评估任务"""
    click.echo(f"开始评估任务...")
    click.echo(f"输入文件: {input_file}")
    click.echo(f"输出目录: {output_dir}")
    
    try:
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        # 初始化评估器
        selected_evaluators = []
        if 'exact_match' in evaluators:
            selected_evaluators.append(ExactMatchEvaluator())
        if 'execution_accuracy' in evaluators:
            selected_evaluators.append(ExecutionAccuracyEvaluator())
        
        # 创建评估框架
        framework = NL2SQLEvaluationFramework(evaluators=selected_evaluators)
        
        # 初始化处理器
        processor = CSVProcessor(input_file)
        
        # 验证文件
        if not processor.validate_file():
            click.echo(f"错误: 文件验证失败 - {input_file}")
            return
        
        # 读取数据
        data = processor.read_csv()
        if not data:
            click.echo("错误: 没有读取到有效数据")
            return
        
        # 转换数据格式以匹配评估框架的期望
        formatted_data = []
        for item in data:
            formatted_item = {
                'question': item['user_question'],
                'expected_sql': item['expect_sql'],
                'actual_sql': item['actual_sql']
            }
            formatted_data.append(formatted_item)
        
        # 运行评估
        results = framework.evaluate_dataset(
            formatted_data, 
            batch_name=batch_name,
            save_to_db=False
        )
        
        # 保存结果
        output_file = os.path.join(output_dir, f"evaluation_results_{batch_name or 'default'}.json")
        framework.save_results(results, output_file)
        
        click.echo(f"评估完成! 结果保存到: {output_file}")
        
    except Exception as e:
        click.echo(f"评估失败: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--host', default='localhost', help='数据库主机')
@click.option('--port', default=5432, help='数据库端口')
@click.option('--database', required=True, help='数据库名称')
@click.option('--username', required=True, help='用户名')
@click.option('--password', required=True, help='密码')
def test_db(host, port, database, username, password):
    """测试数据库连接"""
    click.echo("测试数据库连接...")
    
    try:
        config = {
            'host': host,
            'port': port,
            'database': database,
            'user': username,
            'password': password
        }
        
        db_manager = DatabaseManager(config)
        if db_manager.test_connection():
            click.echo("✓ 数据库连接成功!")
        else:
            click.echo("✗ 数据库连接失败!", err=True)
            sys.exit(1)
            
    except Exception as e:
        click.echo(f"✗ 数据库连接失败: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--port', default=5000, help='Web服务器端口')
@click.option('--host', default='127.0.0.1', help='Web服务器主机')
@click.option('--debug', is_flag=True, help='启用调试模式')
def web(port, host, debug):
    """启动Web服务器"""
    click.echo(f"启动Web服务器 http://{host}:{port}")
    
    try:
        # 动态导入Flask应用
        from scripts.tools.web_server import app
        app.run(host=host, port=port, debug=debug)
        
    except ImportError as e:
        click.echo(f"✗ 无法启动Web服务器: {str(e)}", err=True)
        click.echo("请确保已安装Flask: pip install flask flask-cors")
        sys.exit(1)
    except Exception as e:
        click.echo(f"✗ Web服务器启动失败: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--batch-id', help='批次ID')
@click.option('--limit', default=10, help='显示结果数量限制')
def results(batch_id, limit):
    """查看评估结果"""
    click.echo("查询评估结果...")
    
    try:
        db_manager = DatabaseManager()
        
        if batch_id:
            # 查询特定批次结果
            results = db_manager.get_batch_results(batch_id, limit=limit)
            click.echo(f"批次 {batch_id} 的评估结果:")
        else:
            # 查询最近的结果
            results = db_manager.get_recent_results(limit=limit)
            click.echo(f"最近 {limit} 条评估结果:")
        
        if results:
            for result in results:
                click.echo(f"- ID: {result.get('id')}, 分数: {result.get('score'):.4f}")
        else:
            click.echo("暂无评估结果")
            
    except Exception as e:
        click.echo(f"查询失败: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
def init():
    """初始化项目配置"""
    click.echo("初始化Text2SQL项目...")
    
    try:
        # 创建必要的目录
        directories = ['logs', 'reports', 'examples', 'config']
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            click.echo(f"✓ 创建目录: {directory}")
        
        # 检查配置文件
        config_files = [
            'config/api_config.py',
            'config/database_config.py', 
            'config/evaluation_config.py'
        ]
        
        for config_file in config_files:
            if os.path.exists(config_file):
                click.echo(f"✓ 配置文件存在: {config_file}")
            else:
                click.echo(f"⚠ 配置文件缺失: {config_file}")
        
        click.echo("初始化完成!")
        
    except Exception as e:
        click.echo(f"初始化失败: {str(e)}", err=True)
        sys.exit(1)


def main():
    """主入口函数"""
    cli()


if __name__ == '__main__':
    main()