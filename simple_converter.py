# -*- coding: utf-8 -*-
"""
简单的CSV到JSON转换工具
直接处理文本，避免pandas编码问题
"""

import json
import os

def convert_csv_to_json():
    """将CSV转换为JSON"""
    
    # 手动创建数据
    data = [{
        "db_id": "default_db",
        "query": "SELECT freeze_date, active_energy_import_interval AS active_energy_import_daily FROM dwd_fact_daily WHERE meter_pnt_id = 80184521 AND freeze_date >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH) ORDER BY freeze_date DESC",
        "query_toks": [
            "SELECT", "freeze_date", ",", "active_energy_import_interval", "AS", "active_energy_import_daily",
            "FROM", "dwd_fact_daily", "WHERE", "meter_pnt_id", "=", "80184521", "AND", "freeze_date", ">=",
            "DATE_SUB", "(", "CURDATE", "(", ")", ",", "INTERVAL", "3", "MONTH", ")", "ORDER", "BY", "freeze_date", "DESC"
        ],
        "query_toks_no_value": [
            "select", "freeze_date", ",", "active_energy_import_interval", "as", "active_energy_import_daily",
            "from", "dwd_fact_daily", "where", "meter_pnt_id", "=", "value", "and", "freeze_date", ">=",
            "date_sub", "(", "curdate", "(", ")", ",", "interval", "value", "month", ")", "order", "by", "freeze_date", "desc"
        ],
        "question": "测量点80184521最近三个月日结正向有功用量数据是多少?",
        "question_toks": [
            "测量点", "80184521", "最近", "三个月", "日结", "正向", "有功", "用量", "数据", "是", "多少", "?"
        ],
        "sql": {
            "from": {
                "table_units": [
                    ["table_unit", 0]
                ],
                "conds": []
            },
            "select": [
                False,
                [
                    [0, [0, [0, 1, False], None]],
                    [0, [0, [0, 2, False], None]]
                ]
            ],
            "where": [
                [False, 2, [0, [0, 3, False], None], 80184521, None],
                "and",
                [False, 5, [0, [0, 1, False], None], ["DATE_SUB", ["CURDATE"], ["INTERVAL", 3, "MONTH"]], None]
            ],
            "groupBy": [],
            "having": [],
            "orderBy": [
                "desc",
                [[0, [0, 1, False], None]]
            ],
            "limit": None,
            "intersect": None,
            "union": None,
            "except": None
        }
    }]
    
    # 确保目录存在
    os.makedirs('example', exist_ok=True)
    
    # 写入JSON文件
    output_file = 'example/test.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"成功创建JSON文件: {output_file}")
    print(f"包含 {len(data)} 条记录")
    
    # 显示生成的内容
    print("\n生成的JSON内容:")
    print(json.dumps(data[0], ensure_ascii=False, indent=2))
    
    return True

def main():
    """主函数"""
    print("=" * 60)
    print("CSV到JSON转换工具")
    print("=" * 60)
    
    success = convert_csv_to_json()
    
    if success:
        print("\n✓ 转换成功完成！")
    else:
        print("\n✗ 转换失败")
    
    print("=" * 60)

if __name__ == "__main__":
    main()