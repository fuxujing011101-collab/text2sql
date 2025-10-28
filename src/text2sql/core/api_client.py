"""
Text2SQL API客户端模块
用于调用Text2SQL API生成SQL语句
"""

import json
import urllib.request
import urllib.error
import time
from typing import Dict, Any, Optional
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# API配置
TEXT2SQL_API = {
    'url': 'http://10.32.155.115:8002/api/text2sql/generate',
    'headers': {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Authorization': 'Bearer fixed_access_token_123456'
    }
}


class Text2SQLAPIClient:
    """Text2SQL API客户端"""
    
    def __init__(self, api_url: str = None, timeout: int = 30):
        """
        初始化API客户端
        
        Args:
            api_url: API地址，如果为None则使用默认地址
            timeout: 请求超时时间（秒）
        """
        self.api_url = api_url or TEXT2SQL_API['url']
        self.timeout = timeout
        self.headers = TEXT2SQL_API['headers'].copy()
        
    def generate_sql(self, user_question: str) -> Dict[str, Any]:
        """
        调用API生成SQL
        
        Args:
            user_question: 用户问题
            
        Returns:
            Dict: 包含生成结果的字典
                - success: bool, 是否成功
                - sql: str, 生成的SQL（如果成功）
                - error: str, 错误信息（如果失败）
                - metadata: dict, API原始响应
                - processing_time_ms: int, 处理时间（毫秒）
        """
        if not user_question or not user_question.strip():
            return {
                'success': False,
                'error': '问题不能为空',
                'sql': None,
                'metadata': None,
                'processing_time_ms': 0
            }
        
        start_time = time.time()
        
        try:
            # 准备请求数据
            request_data = json.dumps({
                'userQuestion': user_question.strip()
            }).encode('utf-8')
            
            # 创建请求
            req = urllib.request.Request(
                self.api_url,
                data=request_data,
                headers=self.headers
            )
            
            logger.info(f"调用API: {self.api_url}")
            logger.debug(f"请求数据: {user_question[:100]}...")
            
            # 发送请求
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                response_data = response.read().decode('utf-8')
                result = json.loads(response_data)
                
                processing_time_ms = int((time.time() - start_time) * 1000)
                
                logger.debug(f"API响应: {result}")
                
                # 解析响应
                if 'data' in result and result['data'] and 'sql' in result['data']:
                    sql = result['data']['sql']
                    if sql:
                        logger.info(f"API调用成功，处理时间: {processing_time_ms}ms")
                        return {
                            'success': True,
                            'sql': sql,
                            'error': None,
                            'metadata': result,
                            'processing_time_ms': processing_time_ms
                        }
                    else:
                        logger.warning("API返回的SQL为空")
                        return {
                            'success': False,
                            'error': 'API返回的SQL为空',
                            'sql': None,
                            'metadata': result,
                            'processing_time_ms': processing_time_ms
                        }
                else:
                    logger.error(f"API返回数据格式不正确: {result}")
                    return {
                        'success': False,
                        'error': 'API返回数据格式不正确',
                        'sql': None,
                        'metadata': result,
                        'processing_time_ms': processing_time_ms
                    }
                    
        except urllib.error.HTTPError as e:
            processing_time_ms = int((time.time() - start_time) * 1000)
            error_msg = f'HTTP错误 {e.code}: {e.reason}'
            logger.error(f"API调用失败: {error_msg}")
            
            # 尝试读取错误响应
            try:
                error_response = e.read().decode('utf-8')
                logger.error(f"错误响应: {error_response}")
            except:
                pass
                
            return {
                'success': False,
                'error': error_msg,
                'sql': None,
                'metadata': None,
                'processing_time_ms': processing_time_ms
            }
            
        except urllib.error.URLError as e:
            processing_time_ms = int((time.time() - start_time) * 1000)
            error_msg = f'网络错误: {str(e)}'
            logger.error(f"API调用失败: {error_msg}")
            return {
                'success': False,
                'error': error_msg,
                'sql': None,
                'metadata': None,
                'processing_time_ms': processing_time_ms
            }
            
        except json.JSONDecodeError as e:
            processing_time_ms = int((time.time() - start_time) * 1000)
            error_msg = f'JSON解析错误: {str(e)}'
            logger.error(f"API调用失败: {error_msg}")
            return {
                'success': False,
                'error': error_msg,
                'sql': None,
                'metadata': None,
                'processing_time_ms': processing_time_ms
            }
            
        except Exception as e:
            processing_time_ms = int((time.time() - start_time) * 1000)
            error_msg = f'未知错误: {str(e)}'
            logger.error(f"API调用失败: {error_msg}")
            return {
                'success': False,
                'error': error_msg,
                'sql': None,
                'metadata': None,
                'processing_time_ms': processing_time_ms
            }
    
    def batch_generate_sql(self, questions: list, delay_seconds: float = 0.1) -> list:
        """
        批量生成SQL
        
        Args:
            questions: 问题列表
            delay_seconds: 请求间隔时间（秒）
            
        Returns:
            list: 结果列表
        """
        results = []
        total = len(questions)
        
        logger.info(f"开始批量处理{total}个问题")
        
        for i, question in enumerate(questions, 1):
            logger.info(f"处理第{i}/{total}个问题")
            
            result = self.generate_sql(question)
            results.append(result)
            
            # 添加延迟避免请求过于频繁
            if delay_seconds > 0 and i < total:
                time.sleep(delay_seconds)
        
        success_count = sum(1 for r in results if r['success'])
        logger.info(f"批量处理完成，成功: {success_count}/{total}")
        
        return results


def main():
    """测试函数"""
    client = Text2SQLAPIClient()
    
    # 测试单个问题
    test_question = "测量点80184521 最近三个月日结正向有功用量数据是多少?"
    
    print(f"测试问题: {test_question}")
    result = client.generate_sql(test_question)
    
    print(f"调用结果:")
    print(f"  成功: {result['success']}")
    if result['success']:
        print(f"  生成的SQL: {result['sql']}")
        print(f"  处理时间: {result['processing_time_ms']}ms")
    else:
        print(f"  错误: {result['error']}")


if __name__ == "__main__":
    main()