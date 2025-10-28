# -*- coding: utf-8 -*-
"""
简化版Text2SQL Web服务器
使用内置http.server模块，不依赖Flask
"""

import http.server
import socketserver
import json
import urllib.parse
import urllib.request
import os
import pandas as pd
import threading
from datetime import datetime
from mock_evaluation_demo import MockResultSetEvaluator
from evaluation_report_generator import EvaluationReportGenerator

# 配置
PORT = 5001  # 改为5001端口避免冲突
TEXT2SQL_API = {
    'url': 'http://10.32.233.31:32210/api/text2sql/generate',
    'headers': {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer fixed_access_token_123456'
    }
}


class Text2SQLHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        """处理GET请求"""
        if self.path == '/' or self.path == '/index.html':
            self.serve_html()
        elif self.path.startswith('/api/'):
            self.handle_api_get()
        else:
            super().do_GET()

    def do_POST(self):
        """处理POST请求"""
        if self.path.startswith('/api/'):
            self.handle_api_post()
        else:
            self.send_error(404)

    def serve_html(self):
        """返回HTML页面"""
        try:
            with open('text2sql_interface.html', 'r', encoding='utf-8') as f:
                content = f.read()

            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(content.encode('utf-8'))
        except FileNotFoundError:
            self.send_error(404, "HTML文件未找到")

    def handle_api_get(self):
        """处理API GET请求"""
        if self.path == '/api/config':
            self.send_json_response({
                'success': True,
                'config': {
                    'text2sql_api': TEXT2SQL_API['url'],
                    'csv_file': 'example/test.csv'
                }
            })
        else:
            self.send_error(404)

    def handle_api_post(self):
        """处理API POST请求"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            if self.path == '/api/generate-sql':
                self.generate_sql(data)
            elif self.path == '/api/save-record':
                self.save_record(data)
            elif self.path == '/api/execute-sql':
                self.execute_sql(data)
            elif self.path == '/api/test-connection':
                self.test_connection(data)
            elif self.path == '/api/evaluate-csv':
                self.evaluate_csv_file(data)
            elif self.path == '/api/generate-html-report':
                self.generate_html_report(data)
            else:
                self.send_error(404)

        except Exception as e:
            self.send_json_response({
                'success': False,
                'error': f'请求处理失败: {str(e)}'
            })

    def generate_sql(self, data):
        """生成SQL"""
        try:
            user_question = data.get('userQuestion', '').strip()
            if not user_question:
                self.send_json_response({
                    'success': False,
                    'error': '问题不能为空'
                })
                return

            # 调用Text2SQL API
            request_data = json.dumps({'userQuestion': user_question}).encode('utf-8')
            req = urllib.request.Request(
                TEXT2SQL_API['url'],
                data=request_data,
                headers=TEXT2SQL_API['headers']
            )

            with urllib.request.urlopen(req, timeout=30) as response:
                result = json.loads(response.read().decode('utf-8'))

                # 尝试不同的字段名
                sql = result.get('data').get('sql')

                if sql:
                    self.send_json_response({
                        'success': True,
                        'sql': sql,
                        'metadata': result
                    })
                else:
                    self.send_json_response({
                        'success': False,
                        'error': 'API返回数据格式不正确',
                        'raw_response': result
                    })

        except urllib.error.URLError as e:
            self.send_json_response({
                'success': False,
                'error': f'API调用失败: {str(e)}'
            })
        except Exception as e:
            self.send_json_response({
                'success': False,
                'error': f'生成SQL失败: {str(e)}'
            })

    def save_record(self, data):
        """保存记录到CSV"""
        try:
            user_question = data.get('user_question', '').strip()
            actual_sql = data.get('actual_sql', '').strip()
            expect_sql = data.get('expect_sql', '').strip()

            if not all([user_question, actual_sql, expect_sql]):
                self.send_json_response({
                    'success': False,
                    'error': '所有字段都必须填写'
                })
                return

            csv_file_path = 'example/test.csv'

            # 确保目录存在
            os.makedirs(os.path.dirname(csv_file_path), exist_ok=True)

            # 准备新记录，清除SQL中的换行符和多余空格
            new_record = {
                'user_question': user_question,
                'expect_sql': ' '.join(expect_sql.split()),  # 清除换行和多余空格
                'actual_sql': ' '.join(actual_sql.split())  # 清除换行和多余空格
            }

            # 检查文件是否存在
            if os.path.exists(csv_file_path):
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
                        self.send_json_response({
                            'success': False,
                            'error': '无法读取CSV文件，编码问题'
                        })
                        return

                # 添加新记录
                df = pd.concat([df, pd.DataFrame([new_record])], ignore_index=True)
            else:
                # 创建新的DataFrame
                df = pd.DataFrame([new_record])

            # 保存到CSV文件
            df.to_csv(csv_file_path, index=False, encoding='utf-8')

            # 执行manager.cmd脚本
            try:
                import subprocess
                manager_cmd_path = os.path.join(os.path.dirname(csv_file_path), 'manager.cmd')
                if os.path.exists(manager_cmd_path):
                    # 在后台执行manager.cmd，不等待完成
                    subprocess.Popen(
                        [manager_cmd_path],
                        cwd=os.path.dirname(manager_cmd_path),
                        shell=True,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL
                    )
                    print(f"已执行manager.cmd脚本: {manager_cmd_path}")
                else:
                    print(f"manager.cmd文件不存在: {manager_cmd_path}")
            except Exception as e:
                print(f"执行manager.cmd失败: {e}")
                # 不影响保存操作，继续执行

            self.send_json_response({
                'success': True,
                'message': f'记录已保存到 {csv_file_path}',
                'total_records': len(df)
            })

        except Exception as e:
            self.send_json_response({
                'success': False,
                'error': f'保存记录失败: {str(e)}'
            })

    def execute_sql(self, data):
        """执行SQL"""
        try:
            sql = data.get('sql', '').strip()
            if not sql:
                self.send_json_response({
                    'success': False,
                    'error': 'SQL语句不能为空'
                })
                return

            # 安全检查：只允许SELECT语句
            sql_upper = sql.upper().strip()
            if not sql_upper.startswith('SELECT'):
                self.send_json_response({
                    'success': False,
                    'error': '出于安全考虑，只允许执行SELECT查询'
                })
                return

            # 自动添加LIMIT 10限制返回数据量
            if 'LIMIT' not in sql_upper:
                # 如果SQL以分号结尾，去掉分号再添加LIMIT
                if sql.rstrip().endswith(';'):
                    sql = sql.rstrip()[:-1]
                sql = f"SELECT * FROM ({sql}) AS temp LIMIT 10"

            # 从config.py读取数据库配置
            try:
                from config import DATABASE_CONFIG

                import pymysql
                connection = pymysql.connect(
                    host=DATABASE_CONFIG['host'],
                    port=DATABASE_CONFIG['port'],
                    user=DATABASE_CONFIG['username'],
                    password=DATABASE_CONFIG['password'],
                    database=DATABASE_CONFIG['database'],
                    charset='utf8mb4',
                    cursorclass=pymysql.cursors.DictCursor
                )

                try:
                    with connection.cursor() as cursor:
                        cursor.execute(sql)
                        results = cursor.fetchall()

                        # 将所有数据转换为字符串格式，解决datetime序列化问题
                        serializable_results = []
                        for row in results:
                            serializable_row = {}
                            for key, value in row.items():
                                if value is None:
                                    serializable_row[key] = None
                                elif isinstance(value, (datetime, pd.Timestamp)):
                                    # 将datetime对象转换为字符串
                                    serializable_row[key] = str(value)
                                elif hasattr(value, 'isoformat'):
                                    # 处理其他日期时间类型
                                    serializable_row[key] = value.isoformat()
                                else:
                                    # 其他类型转换为字符串
                                    serializable_row[key] = str(value)
                            serializable_results.append(serializable_row)

                        self.send_json_response({
                            'success': True,
                            'results': serializable_results,
                            'row_count': len(serializable_results),
                            'columns': list(serializable_results[0].keys()) if serializable_results else [],
                            'executed_sql': sql  # 返回实际执行的SQL
                        })

                finally:
                    connection.close()

            except ImportError:
                self.send_json_response({
                    'success': False,
                    'error': '数据库配置文件未找到，请检查config.py'
                })
            except Exception as e:
                self.send_json_response({
                    'success': False,
                    'error': f'数据库错误: {str(e)}'
                })

        except Exception as e:
            self.send_json_response({
                'success': False,
                'error': f'执行SQL失败: {str(e)}'
            })

    def test_connection(self, data):
        """测试数据库连接"""
        try:
            # 从请求数据或config.py获取数据库配置
            if data and 'host' in data:
                # 使用请求中的配置
                db_config = data
            else:
                # 使用config.py中的配置
                try:
                    from config import DATABASE_CONFIG
                    db_config = DATABASE_CONFIG
                except ImportError:
                    self.send_json_response({
                        'success': False,
                        'error': '数据库配置文件未找到，请检查config.py'
                    })
                    return

            import pymysql
            connection = pymysql.connect(
                host=db_config['host'],
                port=db_config['port'],
                user=db_config['user'],
                password=db_config['password'],
                database=db_config['database'],
                charset='utf8mb4'
            )

            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    result = cursor.fetchone()

                    self.send_json_response({
                        'success': True,
                        'message': '数据库连接成功',
                        'server_info': connection.get_server_info(),
                        'config': {
                            'host': db_config['host'],
                            'port': db_config['port'],
                            'database': db_config['database']
                        }
                    })

            finally:
                connection.close()

        except ImportError as e:
            if 'pymysql' in str(e):
                self.send_json_response({
                    'success': False,
                    'error': 'PyMySQL模块未安装，请运行: pip install pymysql'
                })
            else:
                self.send_json_response({
                    'success': False,
                    'error': f'导入错误: {str(e)}'
                })
        except Exception as e:
            self.send_json_response({
                'success': False,
                'error': f'数据库连接失败: {str(e)}'
            })

    def evaluate_csv_file(self, data):
        """评估CSV文件"""
        try:
            csv_file_path = data.get('csv_file_path', 'example/test.csv')
            
            # 使用模拟评估器
            evaluator = MockResultSetEvaluator()
            results = evaluator.evaluate_csv(csv_file_path)
            
            # 生成报告
            report = evaluator.generate_report("latest_evaluation_report.json")
            
            response = {
                "success": True,
                "message": "CSV文件评估完成",
                "report": report,
                "total_records": len(results),
                "report_file": "latest_evaluation_report.json"
            }
            
        except Exception as e:
            response = {
                "success": False,
                "error": f"评估失败: {str(e)}"
            }
        
        self.send_json_response(response)
    
    def generate_html_report(self, data):
        """生成HTML报告"""
        try:
            json_report_path = data.get('json_report_path', 'latest_evaluation_report.json')
            html_output_path = data.get('html_output_path', 'latest_evaluation_report.html')
            
            # 检查JSON报告文件是否存在
            if not os.path.exists(json_report_path):
                response = {
                    "success": False,
                    "error": "JSON报告文件不存在，请先运行评估"
                }
            else:
                # 生成HTML报告
                generator = EvaluationReportGenerator(json_report_path)
                html_file = generator.generate_html_report(html_output_path)
                
                response = {
                    "success": True,
                    "message": "HTML报告生成成功",
                    "html_file": html_file,
                    "download_url": f"/{html_output_path}"
                }
            
        except Exception as e:
            response = {
                "success": False,
                "error": f"HTML报告生成失败: {str(e)}"
            }
        
        self.send_json_response(response)

    def send_json_response(self, data):
        """发送JSON响应"""
        response = json.dumps(data, ensure_ascii=False, indent=2)

        self.send_response(200)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(response.encode('utf-8'))

    def do_OPTIONS(self):
        """处理OPTIONS请求（CORS预检）"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()


def main():
    """启动服务器"""
    print("=" * 60)
    print("Text2SQL 简化版Web服务器")
    print("=" * 60)
    print(f"服务器地址: http://localhost:{PORT}")
    print(f"Text2SQL API: {TEXT2SQL_API['url']}")
    print("=" * 60)

    try:
        with socketserver.TCPServer(("", PORT), Text2SQLHandler) as httpd:
            print(f"服务器已启动，监听端口 {PORT}")
            print("按 Ctrl+C 停止服务器")
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n服务器已停止")
    except Exception as e:
        print(f"服务器启动失败: {e}")


if __name__ == "__main__":
    main()
