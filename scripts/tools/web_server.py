# -*- coding: utf-8 -*-
"""
Text2SQL Web服务器
提供API接口支持前端界面功能
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests
import pandas as pd
import pymysql
import json
import os
import hashlib
from datetime import datetime
from config.api_config import DATABASE_CONFIG
from config.evaluation_config import EVALUATION_CONFIG

app = Flask(__name__)
CORS(app)  # 允许跨域请求

# Text2SQL API配置
TEXT2SQL_API = {
    'url': 'http://10.32.155.115:8002/api/text2sql/generate',
    'headers': {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer fixed_access_token_123456'
    }
}

@app.route('/')
def index():
    """返回主页面"""
    return send_from_directory('.', 'text2sql_interface.html')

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
            # 假设API返回格式包含sql字段
            if 'sql' in result:
                return jsonify({
                    'success': True,
                    'sql': result['sql'],
                    'metadata': result.get('metadata', {})
                })
            elif(result.get("data").get("sql")):
                return jsonify({
                    'success': True,
                    'sql': result.get("data").get("sql"),
                    'metadata': result.get('metadata', {})
                })
            else:
                # 如果API返回格式不同，尝试其他可能的字段名
                possible_fields = ['query', 'generated_sql', 'result', 'data']
                for field in possible_fields:
                    if field in result:
                        return jsonify({
                            'success': True,
                            'sql': result[field],
                            'metadata': result
                        })
                
                return jsonify({
                    'success': False,
                    'error': 'API返回数据格式不正确',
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
        sql_upper = sql.upper().strip()
        if not sql_upper.startswith('SELECT'):
            return jsonify({'success': False, 'error': '出于安全考虑，只允许执行SELECT查询'})
        
        # 连接数据库
        connection = pymysql.connect(
            host=DATABASE_CONFIG['host'],
            port=DATABASE_CONFIG['port'],
            user=DATABASE_CONFIG['user'],
            password=DATABASE_CONFIG['password'],
            database=DATABASE_CONFIG['database'],
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql)
                results = cursor.fetchall()
                
                return jsonify({
                    'success': True,
                    'results': results,
                    'row_count': len(results),
                    'columns': list(results[0].keys()) if results else []
                })
                
        finally:
            connection.close()
            
    except pymysql.Error as e:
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
def test_connection():
    """测试数据库连接"""
    try:
        connection = pymysql.connect(
            host=DATABASE_CONFIG['host'],
            port=DATABASE_CONFIG['port'],
            user=DATABASE_CONFIG['user'],
            password=DATABASE_CONFIG['password'],
            database=DATABASE_CONFIG['database'],
            charset='utf8mb4'
        )
        
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                
                return jsonify({
                    'success': True,
                    'message': '数据库连接成功',
                    'server_info': connection.get_server_info()
                })
                
        finally:
            connection.close()
            
    except pymysql.Error as e:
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