#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NL2SQL评估报告生成器
生成美观的HTML格式评估报告
"""

import json
import pandas as pd
from datetime import datetime
from typing import Dict, Any, List

class EvaluationReportGenerator:
    """评估报告生成器"""
    
    def __init__(self, json_report_path: str):
        """初始化报告生成器"""
        with open(json_report_path, 'r', encoding='utf-8') as f:
            self.report_data = json.load(f)
    
    def generate_html_report(self, output_path: str = "evaluation_report.html"):
        """生成HTML格式的评估报告"""
        html_content = self._generate_html_content()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"HTML报告已生成: {output_path}")
        return output_path
    
    def _generate_html_content(self) -> str:
        """生成HTML内容"""
        summary = self.report_data['evaluation_summary']
        details = self.report_data['detailed_results']
        
        html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NL2SQL结果集相似度评估报告</title>
    <style>
        {self._get_css_styles()}
    </style>
</head>
<body>
    <div class="container">
        <header class="report-header">
            <h1>🔍 NL2SQL结果集相似度评估报告</h1>
            <p class="report-subtitle">基于Result-set Similarity的Text2SQL质量评估</p>
            <p class="report-time">生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </header>

        {self._generate_summary_section(summary)}
        {self._generate_distribution_section(summary)}
        {self._generate_details_section(details)}
        {self._generate_insights_section(summary, details)}
        
        <footer class="report-footer">
            <p>© 2024 NL2SQL Evaluation Framework - Powered by Result-set Similarity Algorithm</p>
        </footer>
    </div>
    
    <script>
        {self._get_javascript()}
    </script>
</body>
</html>
        """
        return html
    
    def _generate_summary_section(self, summary: Dict[str, Any]) -> str:
        """生成摘要部分"""
        return f"""
        <section class="summary-section">
            <h2>📊 评估摘要</h2>
            <div class="metrics-grid">
                <div class="metric-card">
                    <div class="metric-value">{summary['total_records']}</div>
                    <div class="metric-label">总记录数</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">{summary['exact_match_rate']:.2%}</div>
                    <div class="metric-label">精确匹配率</div>
                    <div class="metric-detail">{summary['exact_match_count']} / {summary['total_records']}</div>
                </div>
                <div class="metric-card highlight">
                    <div class="metric-value">{summary['average_result_set_similarity']:.4f}</div>
                    <div class="metric-label">平均结果集相似度</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">{summary['average_structure_similarity']:.4f}</div>
                    <div class="metric-label">平均结构相似度</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">{summary['average_content_similarity']:.4f}</div>
                    <div class="metric-label">平均内容相似度</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">{summary['average_sql_complexity']:.2f}</div>
                    <div class="metric-label">平均SQL复杂度</div>
                </div>
            </div>
        </section>
        """
    
    def _generate_distribution_section(self, summary: Dict[str, Any]) -> str:
        """生成分布统计部分"""
        dist = summary['similarity_distribution']
        return f"""
        <section class="distribution-section">
            <h2>📈 相似度分布</h2>
            <div class="distribution-grid">
                <div class="distribution-card high">
                    <div class="distribution-icon">🟢</div>
                    <div class="distribution-content">
                        <h3>高相似度 (≥0.8)</h3>
                        <div class="distribution-value">{dist['high_similarity_count']} 条</div>
                        <div class="distribution-percent">{dist['high_similarity_rate']:.2%}</div>
                    </div>
                </div>
                <div class="distribution-card medium">
                    <div class="distribution-icon">🟡</div>
                    <div class="distribution-content">
                        <h3>中等相似度 (0.5-0.8)</h3>
                        <div class="distribution-value">{dist['medium_similarity_count']} 条</div>
                        <div class="distribution-percent">{dist['medium_similarity_rate']:.2%}</div>
                    </div>
                </div>
                <div class="distribution-card low">
                    <div class="distribution-icon">🔴</div>
                    <div class="distribution-content">
                        <h3>低相似度 (<0.5)</h3>
                        <div class="distribution-value">{dist['low_similarity_count']} 条</div>
                        <div class="distribution-percent">{dist['low_similarity_rate']:.2%}</div>
                    </div>
                </div>
            </div>
        </section>
        """
    
    def _generate_details_section(self, details: List[Dict[str, Any]]) -> str:
        """生成详细结果部分"""
        details_html = """
        <section class="details-section">
            <h2>📋 详细评估结果</h2>
            <div class="table-container">
                <table class="results-table">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>问题</th>
                            <th>相似度等级</th>
                            <th>结果集相似度</th>
                            <th>结构相似度</th>
                            <th>内容相似度</th>
                            <th>SQL复杂度</th>
                            <th>精确匹配</th>
                            <th>操作</th>
                        </tr>
                    </thead>
                    <tbody>
        """
        
        for detail in details:
            level_class = detail['similarity_level'].lower()
            level_icon = {"高": "🟢", "中": "🟡", "低": "🔴"}.get(detail['similarity_level'], "⚪")
            match_icon = "✅" if detail['exact_match'] else "❌"
            
            details_html += f"""
                        <tr class="result-row {level_class}">
                            <td>{detail['record_id']}</td>
                            <td class="question-cell" title="{detail['question']}">{detail['question'][:50]}...</td>
                            <td class="level-cell">
                                <span class="level-badge {level_class}">
                                    {level_icon} {detail['similarity_level']}
                                </span>
                            </td>
                            <td class="similarity-cell">{detail['result_set_similarity']:.4f}</td>
                            <td class="similarity-cell">{detail['structure_similarity']:.4f}</td>
                            <td class="similarity-cell">{detail['content_similarity']:.4f}</td>
                            <td class="complexity-cell">{detail['sql_complexity_score']:.2f}</td>
                            <td class="match-cell">{match_icon}</td>
                            <td class="action-cell">
                                <button class="detail-btn" onclick="showDetail({detail['record_id']})">详情</button>
                            </td>
                        </tr>
            """
        
        details_html += """
                    </tbody>
                </table>
            </div>
        </section>
        """
        
        # 添加详情模态框
        details_html += self._generate_detail_modals(details)
        
        return details_html
    
    def _generate_detail_modals(self, details: List[Dict[str, Any]]) -> str:
        """生成详情模态框"""
        modals_html = ""
        
        for detail in details:
            modals_html += f"""
            <div id="modal-{detail['record_id']}" class="modal">
                <div class="modal-content">
                    <div class="modal-header">
                        <h3>记录 {detail['record_id']} 详细信息</h3>
                        <span class="close" onclick="closeModal({detail['record_id']})">&times;</span>
                    </div>
                    <div class="modal-body">
                        <div class="detail-section">
                            <h4>🤔 用户问题</h4>
                            <p class="question-text">{detail['question']}</p>
                        </div>
                        
                        <div class="detail-section">
                            <h4>✅ 期望SQL</h4>
                            <pre class="sql-code expect-sql">{detail['expect_sql']}</pre>
                        </div>
                        
                        <div class="detail-section">
                            <h4>🔄 实际SQL</h4>
                            <pre class="sql-code actual-sql">{detail['actual_sql']}</pre>
                        </div>
                        
                        <div class="metrics-row">
                            <div class="metric-item">
                                <span class="metric-name">结果集相似度:</span>
                                <span class="metric-value">{detail['result_set_similarity']:.4f}</span>
                            </div>
                            <div class="metric-item">
                                <span class="metric-name">结构相似度:</span>
                                <span class="metric-value">{detail['structure_similarity']:.4f}</span>
                            </div>
                            <div class="metric-item">
                                <span class="metric-name">内容相似度:</span>
                                <span class="metric-value">{detail['content_similarity']:.4f}</span>
                            </div>
                            <div class="metric-item">
                                <span class="metric-name">SQL复杂度:</span>
                                <span class="metric-value">{detail['sql_complexity_score']:.2f}</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            """
        
        return modals_html
    
    def _generate_insights_section(self, summary: Dict[str, Any], details: List[Dict[str, Any]]) -> str:
        """生成洞察分析部分"""
        # 分析最佳和最差案例
        best_case = max(details, key=lambda x: x['result_set_similarity'])
        worst_case = min(details, key=lambda x: x['result_set_similarity'])
        
        # 分析复杂度与相似度的关系
        high_complexity = [d for d in details if d['sql_complexity_score'] > 5]
        avg_high_complexity_sim = sum(d['result_set_similarity'] for d in high_complexity) / len(high_complexity) if high_complexity else 0
        
        return f"""
        <section class="insights-section">
            <h2>💡 评估洞察</h2>
            <div class="insights-grid">
                <div class="insight-card">
                    <h3>🏆 最佳案例</h3>
                    <p><strong>记录 {best_case['record_id']}</strong></p>
                    <p>相似度: {best_case['result_set_similarity']:.4f}</p>
                    <p class="insight-question">{best_case['question'][:60]}...</p>
                </div>
                
                <div class="insight-card">
                    <h3>⚠️ 待改进案例</h3>
                    <p><strong>记录 {worst_case['record_id']}</strong></p>
                    <p>相似度: {worst_case['result_set_similarity']:.4f}</p>
                    <p class="insight-question">{worst_case['question'][:60]}...</p>
                </div>
                
                <div class="insight-card">
                    <h3>📊 质量评估</h3>
                    <p>整体质量: <strong>{'优秀' if summary['average_result_set_similarity'] >= 0.8 else '良好' if summary['average_result_set_similarity'] >= 0.6 else '需改进'}</strong></p>
                    <p>高相似度占比: {summary['similarity_distribution']['high_similarity_rate']:.1%}</p>
                    <p>建议: {'继续保持' if summary['average_result_set_similarity'] >= 0.8 else '优化低相似度案例'}</p>
                </div>
                
                <div class="insight-card">
                    <h3>🔧 复杂度分析</h3>
                    <p>平均复杂度: {summary['average_sql_complexity']:.2f}</p>
                    <p>高复杂度案例: {len(high_complexity)} 个</p>
                    <p>高复杂度平均相似度: {avg_high_complexity_sim:.4f}</p>
                </div>
            </div>
        </section>
        """
    
    def _get_css_styles(self) -> str:
        """获取CSS样式"""
        return """
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background: white;
            margin-top: 20px;
            margin-bottom: 20px;
            border-radius: 10px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }
        
        .report-header {
            text-align: center;
            padding: 30px 0;
            border-bottom: 3px solid #667eea;
            margin-bottom: 30px;
        }
        
        .report-header h1 {
            font-size: 2.5em;
            color: #667eea;
            margin-bottom: 10px;
        }
        
        .report-subtitle {
            font-size: 1.2em;
            color: #666;
            margin-bottom: 10px;
        }
        
        .report-time {
            color: #999;
            font-size: 0.9em;
        }
        
        .summary-section, .distribution-section, .details-section, .insights-section {
            margin-bottom: 40px;
        }
        
        .summary-section h2, .distribution-section h2, .details-section h2, .insights-section h2 {
            font-size: 1.8em;
            color: #333;
            margin-bottom: 20px;
            border-left: 4px solid #667eea;
            padding-left: 15px;
        }
        
        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .metric-card {
            background: #f8f9fa;
            padding: 25px;
            border-radius: 10px;
            text-align: center;
            border: 2px solid #e9ecef;
            transition: transform 0.3s ease;
        }
        
        .metric-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }
        
        .metric-card.highlight {
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border-color: #667eea;
        }
        
        .metric-value {
            font-size: 2.5em;
            font-weight: bold;
            margin-bottom: 10px;
        }
        
        .metric-label {
            font-size: 1.1em;
            color: #666;
        }
        
        .metric-card.highlight .metric-label {
            color: #fff;
        }
        
        .metric-detail {
            font-size: 0.9em;
            color: #999;
            margin-top: 5px;
        }
        
        .distribution-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
        }
        
        .distribution-card {
            display: flex;
            align-items: center;
            padding: 20px;
            border-radius: 10px;
            border: 2px solid;
        }
        
        .distribution-card.high {
            background: #d4edda;
            border-color: #28a745;
        }
        
        .distribution-card.medium {
            background: #fff3cd;
            border-color: #ffc107;
        }
        
        .distribution-card.low {
            background: #f8d7da;
            border-color: #dc3545;
        }
        
        .distribution-icon {
            font-size: 2em;
            margin-right: 15px;
        }
        
        .distribution-content h3 {
            margin-bottom: 10px;
            font-size: 1.1em;
        }
        
        .distribution-value {
            font-size: 1.5em;
            font-weight: bold;
        }
        
        .distribution-percent {
            font-size: 1.2em;
            color: #666;
        }
        
        .table-container {
            overflow-x: auto;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        
        .results-table {
            width: 100%;
            border-collapse: collapse;
            background: white;
        }
        
        .results-table th {
            background: #667eea;
            color: white;
            padding: 15px 10px;
            text-align: left;
            font-weight: 600;
        }
        
        .results-table td {
            padding: 12px 10px;
            border-bottom: 1px solid #eee;
        }
        
        .result-row:hover {
            background: #f8f9fa;
        }
        
        .question-cell {
            max-width: 200px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }
        
        .level-badge {
            padding: 5px 10px;
            border-radius: 20px;
            font-size: 0.9em;
            font-weight: bold;
        }
        
        .level-badge.高 {
            background: #d4edda;
            color: #155724;
        }
        
        .level-badge.中 {
            background: #fff3cd;
            color: #856404;
        }
        
        .level-badge.低 {
            background: #f8d7da;
            color: #721c24;
        }
        
        .similarity-cell, .complexity-cell {
            font-family: monospace;
            font-weight: bold;
        }
        
        .detail-btn {
            background: #667eea;
            color: white;
            border: none;
            padding: 8px 15px;
            border-radius: 5px;
            cursor: pointer;
            transition: background 0.3s ease;
        }
        
        .detail-btn:hover {
            background: #5a6fd8;
        }
        
        .insights-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 20px;
        }
        
        .insight-card {
            background: #f8f9fa;
            padding: 20px;
            border-radius: 10px;
            border-left: 4px solid #667eea;
        }
        
        .insight-card h3 {
            margin-bottom: 15px;
            color: #333;
        }
        
        .insight-question {
            font-style: italic;
            color: #666;
            margin-top: 10px;
        }
        
        .modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.5);
        }
        
        .modal-content {
            background-color: white;
            margin: 5% auto;
            padding: 0;
            border-radius: 10px;
            width: 90%;
            max-width: 800px;
            max-height: 80vh;
            overflow-y: auto;
        }
        
        .modal-header {
            background: #667eea;
            color: white;
            padding: 20px;
            border-radius: 10px 10px 0 0;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .close {
            font-size: 28px;
            font-weight: bold;
            cursor: pointer;
        }
        
        .close:hover {
            opacity: 0.7;
        }
        
        .modal-body {
            padding: 20px;
        }
        
        .detail-section {
            margin-bottom: 20px;
        }
        
        .detail-section h4 {
            margin-bottom: 10px;
            color: #333;
        }
        
        .question-text {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            border-left: 4px solid #667eea;
        }
        
        .sql-code {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            border: 1px solid #ddd;
            overflow-x: auto;
            font-family: 'Courier New', monospace;
            font-size: 0.9em;
            line-height: 1.4;
        }
        
        .expect-sql {
            border-left: 4px solid #28a745;
        }
        
        .actual-sql {
            border-left: 4px solid #dc3545;
        }
        
        .metrics-row {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 20px;
        }
        
        .metric-item {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            text-align: center;
        }
        
        .metric-name {
            display: block;
            font-weight: bold;
            margin-bottom: 5px;
            color: #666;
        }
        
        .metric-value {
            font-size: 1.2em;
            font-weight: bold;
            color: #667eea;
        }
        
        .report-footer {
            text-align: center;
            padding: 20px;
            border-top: 1px solid #eee;
            color: #666;
            font-size: 0.9em;
        }
        
        @media (max-width: 768px) {
            .container {
                margin: 10px;
                padding: 15px;
            }
            
            .report-header h1 {
                font-size: 2em;
            }
            
            .metrics-grid {
                grid-template-columns: 1fr;
            }
            
            .distribution-grid {
                grid-template-columns: 1fr;
            }
            
            .insights-grid {
                grid-template-columns: 1fr;
            }
        }
        """
    
    def _get_javascript(self) -> str:
        """获取JavaScript代码"""
        return """
        function showDetail(recordId) {
            document.getElementById('modal-' + recordId).style.display = 'block';
        }
        
        function closeModal(recordId) {
            document.getElementById('modal-' + recordId).style.display = 'none';
        }
        
        // 点击模态框外部关闭
        window.onclick = function(event) {
            if (event.target.classList.contains('modal')) {
                event.target.style.display = 'none';
            }
        }
        
        // ESC键关闭模态框
        document.addEventListener('keydown', function(event) {
            if (event.key === 'Escape') {
                const modals = document.querySelectorAll('.modal');
                modals.forEach(modal => {
                    modal.style.display = 'none';
                });
            }
        });
        """

def main():
    """主函数"""
    # 生成HTML报告
    generator = EvaluationReportGenerator("mock_evaluation_report.json")
    html_file = generator.generate_html_report("nl2sql_evaluation_report.html")
    
    print(f"✅ HTML评估报告已生成: {html_file}")
    print("📖 请在浏览器中打开查看详细报告")

if __name__ == "__main__":
    main()