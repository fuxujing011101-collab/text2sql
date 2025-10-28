-- 创建评估记录表
CREATE TABLE IF NOT EXISTS text2sql_evaluation_records (
    id SERIAL PRIMARY KEY,
    user_question TEXT NOT NULL,
    expect_sql TEXT NOT NULL,
    actual_sql TEXT,
    generated_sql TEXT,
    api_response JSONB,
    evaluation_status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    error_message TEXT,
    processing_time_ms INTEGER
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_evaluation_status ON text2sql_evaluation_records(evaluation_status);
CREATE INDEX IF NOT EXISTS idx_created_at ON text2sql_evaluation_records(created_at);

-- 添加注释
COMMENT ON TABLE text2sql_evaluation_records IS 'Text2SQL评估记录表';
COMMENT ON COLUMN text2sql_evaluation_records.id IS '主键ID';
COMMENT ON COLUMN text2sql_evaluation_records.user_question IS '用户问题';
COMMENT ON COLUMN text2sql_evaluation_records.expect_sql IS '期望的SQL';
COMMENT ON COLUMN text2sql_evaluation_records.actual_sql IS '实际的SQL';
COMMENT ON COLUMN text2sql_evaluation_records.generated_sql IS 'API生成的SQL';
COMMENT ON COLUMN text2sql_evaluation_records.api_response IS 'API完整响应';
COMMENT ON COLUMN text2sql_evaluation_records.evaluation_status IS '评估状态: pending, success, failed';
COMMENT ON COLUMN text2sql_evaluation_records.created_at IS '创建时间';
COMMENT ON COLUMN text2sql_evaluation_records.updated_at IS '更新时间';
COMMENT ON COLUMN text2sql_evaluation_records.error_message IS '错误信息';
COMMENT ON COLUMN text2sql_evaluation_records.processing_time_ms IS '处理时间(毫秒)';