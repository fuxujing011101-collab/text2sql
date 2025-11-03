# -*- coding: utf-8 -*-
"""
Text2SQL Web服务器
提供API接口支持前端界面功能
"""

import os
import sys

from text2sql.evaluators import ExactMatchEvaluator

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests
import pandas as pd
import psycopg2
import psycopg2.extras
from datetime import datetime
from config.database_config import DATABASE_CONFIG
from config.evaluation_config import EVALUATION_CONFIG

app = Flask(__name__)
CORS(app)  # 允许跨域请求

# Text2SQL API配置
TEXT2SQL_API = {
    'url': 'http://10.32.155.115:8002/api/text2sql_2/generate',
    'headers': {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer fixed_access_token_123456'
    }
}


@app.route('/')
def index():
    """返回主页面"""
    # 获取项目根目录
    project_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
    template_path = os.path.join(project_root, 'web', 'templates')
    return send_from_directory(template_path, 'text2sql_interface.html')


@app.route('/api/generate-sql', methods=['POST'])
def generate_sql():
    """调用Text2SQL API生成SQL"""
    try:
        data = request.get_json()
        user_question = data.get('userQuestion', '').strip()

        if not user_question:
            return jsonify({'success': False, 'error': '问题不能为空'})

        # 调用外部Text2SQL API
        response = requests.post(
            TEXT2SQL_API['url'],
            headers=TEXT2SQL_API['headers'],
            json={'userQuestion': user_question},
            timeout=30
        )

        if response.status_code == 200:
            result = response.json()

            # 检查API是否返回了错误信息
            if not result.get('success', True) and 'error' in result:
                return jsonify({
                    'success': False,
                    'error': f'API错误: {result["error"]}'
                })

            # 尝试提取SQL语句
            sql_content = None

            # 方法1: 直接从sql字段获取
            if 'sql' in result:
                sql_content = result['sql']
            # 方法2: 从data.sql获取
            elif result.get("data") and result["data"].get("sql"):
                sql_content = result["data"]["sql"]
            # 方法3: 从其他可能的字段获取
            else:
                possible_fields = ['query', 'generated_sql', 'result']
                for field in possible_fields:
                    if field in result and result[field]:
                        sql_content = result[field]
                        break
                    elif result.get('data') and result['data'].get(field):
                        sql_content = result['data'][field]
                        break

            if sql_content:
                return jsonify({
                    'success': True,
                    'sql': sql_content,
                    'metadata': result.get('metadata', {}),
                    'raw_response': result  # 用于调试
                })
            else:
                return jsonify({
                    'success': False,
                    'error': 'API返回数据中未找到SQL语句',
                    'raw_response': result
                })
        else:
            return jsonify({
                'success': False,
                'error': f'API调用失败: HTTP {response.status_code}',
                'details': response.text
            })

    except requests.exceptions.Timeout:
        return jsonify({'success': False, 'error': 'API调用超时'})
    except requests.exceptions.ConnectionError:
        return jsonify({'success': False, 'error': 'API连接失败'})
    except Exception as e:
        return jsonify({'success': False, 'error': f'生成SQL失败: {str(e)}'})


@app.route('/api/execute-sql', methods=['POST'])
def execute_sql():
    """执行SQL查询"""
    try:
        data = request.get_json()
        sql = data.get('sql', '').strip()

        if not sql:
            return jsonify({'success': False, 'error': 'SQL语句不能为空'})

        # 安全检查：只允许SELECT语句
        # sql_upper = sql.upper().strip()
        # if not sql_upper.startswith('SELECT'):
        #     return jsonify({'success': False, 'error': '出于安全考虑，只允许执行SELECT查询'})
        from config import API_DATABASE_CONFIG
        # 连接数据库
        connection = psycopg2.connect(
            host=API_DATABASE_CONFIG['host'],
            port=API_DATABASE_CONFIG['port'],
            user=API_DATABASE_CONFIG['user'],
            password=API_DATABASE_CONFIG['password'],
            database=API_DATABASE_CONFIG['database']
        )

        try:
            with connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                cursor.execute(sql)
                results = cursor.fetchall()

                # 将结果转换为字典列表
                results_list = [dict(row) for row in results]

                return jsonify({
                    'success': True,
                    'results': results_list,
                    'row_count': len(results_list),
                    'columns': list(results_list[0].keys()) if results_list else []
                })

        finally:
            connection.close()

    except psycopg2.Error as e:
        return jsonify({
            'success': False,
            'error': f'数据库错误: {str(e)}'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'执行SQL失败: {str(e)}'
        })


@app.route('/api/test-connection', methods=['POST'])
def connection():
    """测试数据库连接"""
    try:
        connection = psycopg2.connect(
            host=DATABASE_CONFIG['host'],
            port=DATABASE_CONFIG['port'],
            user=DATABASE_CONFIG['user'],
            password=DATABASE_CONFIG['password'],
            database=DATABASE_CONFIG['database']
        )

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()

                return jsonify({
                    'success': True,
                    'message': '数据库连接成功',
                    'server_info': f'PostgreSQL {connection.get_parameter_status("server_version")}'
                })

        finally:
            connection.close()

    except psycopg2.Error as e:
        return jsonify({
            'success': False,
            'error': f'数据库连接失败: {str(e)}'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'连接测试失败: {str(e)}'
        })


@app.route('/api/save-record', methods=['POST'])
def save_record():
    """保存记录到CSV文件"""
    try:
        data = request.get_json()
        user_question = data.get('user_question', '').strip()
        actual_sql = data.get('actual_sql', '').strip()
        expect_sql = data.get('expect_sql', '').strip()

        if not all([user_question, actual_sql, expect_sql]):
            return jsonify({'success': False, 'error': '所有字段都必须填写'})

        csv_file_path = EVALUATION_CONFIG['csv_file_path']

        # 确保目录存在
        os.makedirs(os.path.dirname(csv_file_path), exist_ok=True)

        # 检查文件是否存在，如果不存在则创建带标题的文件
        file_exists = os.path.exists(csv_file_path)

        # 准备新记录
        new_record = {
            'user_question': user_question,
            'expect_sql': expect_sql,
            'actual_sql': actual_sql
        }

        if file_exists:
            # 读取现有数据
            try:
                df = pd.read_csv(csv_file_path, encoding='utf-8')
            except UnicodeDecodeError:
                # 尝试其他编码
                for encoding in ['gbk', 'gb2312', 'utf-8-sig']:
                    try:
                        df = pd.read_csv(csv_file_path, encoding=encoding)
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    return jsonify({'success': False, 'error': '无法读取CSV文件，编码问题'})

            # 添加新记录
            df = pd.concat([df, pd.DataFrame([new_record])], ignore_index=True)
        else:
            # 创建新的DataFrame
            df = pd.DataFrame([new_record])

        # 保存到CSV文件
        df.to_csv(csv_file_path, index=False, encoding='utf-8')

        return jsonify({
            'success': True,
            'message': f'记录已保存到 {csv_file_path}',
            'total_records': len(df)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'保存记录失败: {str(e)}'
        })


@app.route('/api/get-records', methods=['GET'])
def get_records():
    """获取CSV文件中的记录"""
    try:
        csv_file_path = EVALUATION_CONFIG['csv_file_path']

        if not os.path.exists(csv_file_path):
            return jsonify({'success': True, 'records': [], 'total': 0})

        # 读取CSV文件
        try:
            df = pd.read_csv(csv_file_path, encoding='utf-8')
        except UnicodeDecodeError:
            # 尝试其他编码
            for encoding in ['gbk', 'gb2312', 'utf-8-sig']:
                try:
                    df = pd.read_csv(csv_file_path, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                return jsonify({'success': False, 'error': '无法读取CSV文件，编码问题'})

        # 转换为字典列表
        records = df.to_dict('records')

        return jsonify({
            'success': True,
            'records': records,
            'total': len(records)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取记录失败: {str(e)}'
        })


@app.route('/api/config', methods=['GET'])
def get_config():
    """获取配置信息"""
    return jsonify({
        'success': True,
        'config': {
            'database': {
                'host': DATABASE_CONFIG['host'],
                'port': DATABASE_CONFIG['port'],
                'database': DATABASE_CONFIG['database']
                # 不返回用户名和密码
            },
            'csv_file': EVALUATION_CONFIG['csv_file_path'],
            'text2sql_api': TEXT2SQL_API['url']
        }
    })


@app.route('/api/evaluate-csv', methods=['POST'])
def evaluate_csv():
    """评估CSV文件中的SQL"""
    try:
        # 导入评估相关模块
        from src.text2sql.processors.csv_processor import CSVProcessor
        from src.text2sql.core.evaluation_framework import NL2SQLEvaluationFramework
        from src.text2sql.evaluators.result_set_similarity_adapter import ResultSetSimilarityAdapter
        from config.api_config import DATABASE_CONFIG

        data = request.get_json()
        csv_file_path = data.get('csvFilePath', EVALUATION_CONFIG['csv_file_path'])
        batch_name = data.get('batchName', f'Web评估_{datetime.now().strftime("%Y%m%d_%H%M%S")}')
        enable_execution = data.get('enableExecution', True)  # 是否启用执行准确性评估

        processor = CSVProcessor(csv_file_path)
        framework = NL2SQLEvaluationFramework()
        framework.add_evaluator(ExactMatchEvaluator())
        framework.add_evaluator(ExactMatchEvaluator())
        try:
            similarity_evaluator = ResultSetSimilarityAdapter(DATABASE_CONFIG)
            framework.add_evaluator(similarity_evaluator)
            print("已添加结果集相似度评估器")
        except Exception as e:
            print(f"结果集相似度评估器初始化失败: {e}")

        # 读取和处理数据
        processor.validate_file()
        csv_data = processor.read_csv()

        # 格式化数据以匹配评估框架的期望格式
        formatted_data = []
        for record in csv_data:
            formatted_data.append({
                'question': record['user_question'],
                'expected_sql': record['expect_sql'],
                'actual_sql': record['actual_sql']
            })

        # 执行评估
        results = framework.evaluate_dataset(formatted_data, batch_name, save_to_db=True)
        
        # 添加评估器信息到结果中
        evaluator_info = {
            'comprehensive_evaluator': False,
            'exact_match': True,
            'execution_accuracy': enable_execution,
            'result_set_similarity': True,
            'total_evaluators': len(framework.evaluators)
        }
        results['evaluator_info'] = evaluator_info

        return jsonify({
            'success': True,
            'results': results,
            'evaluator_info': evaluator_info,
            'message': f'成功评估 {len(formatted_data)} 条记录，使用了 {len(framework.evaluators)} 个评估器'
        })

    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"评估失败详细错误: {error_detail}")
        return jsonify({
            'success': False,
            'error': f'评估失败: {str(e)}',
            'error_detail': error_detail
        })


@app.route('/api/generate-html-report', methods=['POST'])
def generate_html_report():
    """生成HTML评估报告"""
    try:
        data = request.get_json()
        results = data.get('results')

        if not results:
            return jsonify({'success': False, 'error': '没有评估结果数据'})

        # 生成HTML报告
        html_content = generate_evaluation_html_report(results)

        # 保存报告文件
        project_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
        report_path = os.path.join(project_root, 'reports', 'latest_evaluation_report.html')

        # 确保reports目录存在
        os.makedirs(os.path.dirname(report_path), exist_ok=True)

        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return jsonify({
            'success': True,
            'report_path': report_path,
            'message': 'HTML报告生成成功'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'生成报告失败: {str(e)}'
        })


@app.route('/latest_evaluation_report.html')
def serve_latest_report():
    """提供最新的评估报告"""
    try:
        project_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
        reports_dir = os.path.join(project_root, 'reports')
        return send_from_directory(reports_dir, 'latest_evaluation_report.html')
    except Exception as e:
        return jsonify({'success': False, 'error': f'报告文件不存在: {str(e)}'}), 404


def generate_evaluation_html_report(results):
    """生成评估结果的HTML报告"""
    html_template = """
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Text2SQL 评估报告</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
            .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            .header { text-align: center; margin-bottom: 30px; }
            .summary { background: #e3f2fd; padding: 15px; border-radius: 5px; margin-bottom: 20px; }
            .result-item { border: 1px solid #ddd; margin: 10px 0; padding: 15px; border-radius: 5px; }
            .question { font-weight: bold; color: #1976d2; margin-bottom: 10px; }
            .sql-block { background: #f5f5f5; padding: 10px; border-radius: 3px; font-family: monospace; margin: 5px 0; }
            .score { font-weight: bold; color: #4caf50; }
            .error { color: #f44336; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Text2SQL 评估报告</h1>
                <p>生成时间: {timestamp}</p>
            </div>
            
            <div class="summary">
                <h2>评估摘要</h2>
                <p><strong>批次ID:</strong> {batch_id}</p>
                <p><strong>总样本数:</strong> {total_samples}</p>
                <p><strong>平均分数:</strong> {average_score:.4f}</p>
                <p><strong>成功率:</strong> {success_rate:.2%}</p>
            </div>
            
            <div class="detailed-results">
                <h2>详细结果</h2>
                {detailed_results_html}
            </div>
        </div>
    </body>
    </html>
    """

    # 提取摘要信息
    summary = results.get('summary', {})
    batch_id = results.get('batch_id', 'Unknown')
    total_samples = summary.get('total_samples', 0)

    evaluator_stats = summary.get('evaluator_stats', {})
    first_evaluator = list(evaluator_stats.values())[0] if evaluator_stats else {}
    average_score = first_evaluator.get('average_score', 0)
    success_rate = first_evaluator.get('success_rate', 0)

    # 生成详细结果HTML
    detailed_results_html = ""
    for item in results.get('detailed_results', []):
        question = item.get('question', '')
        expected_sql = item.get('expected_sql', '')
        actual_sql = item.get('actual_sql', '')

        evaluations = item.get('evaluations', {})
        first_eval = list(evaluations.values())[0] if evaluations else {}
        score = first_eval.get('score', 0)

        detailed_results_html += f"""
        <div class="result-item">
            <div class="question">问题: {question}</div>
            <div><strong>期望SQL:</strong></div>
            <div class="sql-block">{expected_sql}</div>
            <div><strong>实际SQL:</strong></div>
            <div class="sql-block">{actual_sql}</div>
            <div class="score">评分: {score:.4f}</div>
        </div>
        """

    return html_template.format(
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        batch_id=batch_id,
        total_samples=total_samples,
        average_score=average_score,
        success_rate=success_rate,
        detailed_results_html=detailed_results_html
    )


@app.errorhandler(404)
def not_found(error):
    return jsonify({'success': False, 'error': '接口不存在'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'success': False, 'error': '服务器内部错误'}), 500


def main():
    """启动Web服务器"""
    print("=" * 60)
    print("Text2SQL Web服务器")
    print("=" * 60)
    print(f"服务器地址: http://localhost:5000")
    print(f"Text2SQL API: {TEXT2SQL_API['url']}")
    print(f"数据库: {DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}/{DATABASE_CONFIG['database']}")
    print(f"CSV文件: {EVALUATION_CONFIG['csv_file_path']}")
    print("=" * 60)

    # 启动Flask应用
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True,
        threaded=True,
        use_reloader=False
    )


if __name__ == '__main__':
    main()
