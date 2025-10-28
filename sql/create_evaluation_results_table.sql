-- 创建NL2SQL评估结果表
-- 用于存储评估分析的详细结果

-- 删除已存在的表（如果存在）
DROP TABLE IF EXISTS nl2sql_evaluation_results CASCADE;

-- 创建评估结果主表
CREATE TABLE nl2sql_evaluation_results (
    id SERIAL PRIMARY KEY,
    evaluation_batch_id VARCHAR(50) NOT NULL,  -- 评估批次ID
    source_record_id INTEGER,                  -- 原始记录ID（来自text2sql_evaluation_records表）
    user_question TEXT NOT NULL,              -- 用户问题
    expect_sql TEXT NOT NULL,                 -- 期望SQL
    actual_sql TEXT,                          -- 实际SQL（原始记录中的）
    generated_sql TEXT,                       -- 生成的SQL（API返回的）
    
    -- 评估指标
    exact_match_score DECIMAL(5,4) DEFAULT 0.0,           -- 精确匹配分数 (0-1)
    execution_accuracy_score DECIMAL(5,4) DEFAULT 0.0,    -- 执行准确性分数 (0-1)
    result_similarity_score DECIMAL(5,4) DEFAULT 0.0,     -- 结果集相似度分数 (0-1)
    semantic_similarity_score DECIMAL(5,4) DEFAULT 0.0,   -- 语义相似度分数 (0-1)
    
    -- 评估详情
    exact_match_details JSONB,                -- 精确匹配详细信息
    execution_details JSONB,                  -- 执行详细信息
    similarity_details JSONB,                 -- 相似度详细信息
    
    -- 综合评估
    overall_score DECIMAL(5,4) DEFAULT 0.0,  -- 综合评估分数
    evaluation_status VARCHAR(20) DEFAULT 'pending', -- 评估状态: pending, completed, failed
    
    -- 元数据
    evaluator_version VARCHAR(20),            -- 评估器版本
    evaluation_config JSONB,                  -- 评估配置
    error_message TEXT,                       -- 错误信息（如果评估失败）
    processing_time_ms INTEGER DEFAULT 0,    -- 处理时间（毫秒）
    
    -- 时间戳
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建评估批次汇总表
CREATE TABLE nl2sql_evaluation_batch_summary (
    id SERIAL PRIMARY KEY,
    batch_id VARCHAR(50) UNIQUE NOT NULL,    -- 评估批次ID
    batch_name VARCHAR(200),                 -- 批次名称
    total_samples INTEGER DEFAULT 0,         -- 总样本数
    completed_samples INTEGER DEFAULT 0,     -- 完成评估的样本数
    failed_samples INTEGER DEFAULT 0,        -- 失败的样本数
    
    -- 平均分数
    avg_exact_match_score DECIMAL(5,4) DEFAULT 0.0,
    avg_execution_accuracy_score DECIMAL(5,4) DEFAULT 0.0,
    avg_result_similarity_score DECIMAL(5,4) DEFAULT 0.0,
    avg_semantic_similarity_score DECIMAL(5,4) DEFAULT 0.0,
    avg_overall_score DECIMAL(5,4) DEFAULT 0.0,
    
    -- 最高分数
    max_exact_match_score DECIMAL(5,4) DEFAULT 0.0,
    max_execution_accuracy_score DECIMAL(5,4) DEFAULT 0.0,
    max_result_similarity_score DECIMAL(5,4) DEFAULT 0.0,
    max_semantic_similarity_score DECIMAL(5,4) DEFAULT 0.0,
    max_overall_score DECIMAL(5,4) DEFAULT 0.0,
    
    -- 评估配置和元数据
    evaluation_config JSONB,                 -- 评估配置
    evaluator_version VARCHAR(20),           -- 评估器版本
    total_processing_time_ms BIGINT DEFAULT 0, -- 总处理时间
    
    -- 状态和时间
    status VARCHAR(20) DEFAULT 'running',    -- 批次状态: running, completed, failed
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建评估器配置表
CREATE TABLE nl2sql_evaluator_configs (
    id SERIAL PRIMARY KEY,
    evaluator_name VARCHAR(100) NOT NULL,    -- 评估器名称
    evaluator_type VARCHAR(50) NOT NULL,     -- 评估器类型
    config_data JSONB NOT NULL,              -- 配置数据
    version VARCHAR(20) NOT NULL,            -- 版本
    is_active BOOLEAN DEFAULT true,          -- 是否激活
    description TEXT,                        -- 描述
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(evaluator_name, version)
);

-- 创建索引
CREATE INDEX idx_evaluation_results_batch_id ON nl2sql_evaluation_results(evaluation_batch_id);
CREATE INDEX idx_evaluation_results_source_id ON nl2sql_evaluation_results(source_record_id);
CREATE INDEX idx_evaluation_results_status ON nl2sql_evaluation_results(evaluation_status);
CREATE INDEX idx_evaluation_results_created_at ON nl2sql_evaluation_results(created_at);
CREATE INDEX idx_evaluation_results_overall_score ON nl2sql_evaluation_results(overall_score);

CREATE INDEX idx_batch_summary_batch_id ON nl2sql_evaluation_batch_summary(batch_id);
CREATE INDEX idx_batch_summary_status ON nl2sql_evaluation_batch_summary(status);
CREATE INDEX idx_batch_summary_created_at ON nl2sql_evaluation_batch_summary(created_at);

CREATE INDEX idx_evaluator_configs_name_version ON nl2sql_evaluator_configs(evaluator_name, version);
CREATE INDEX idx_evaluator_configs_active ON nl2sql_evaluator_configs(is_active);

-- 创建更新时间触发器函数
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为表添加更新时间触发器
CREATE TRIGGER update_evaluation_results_updated_at 
    BEFORE UPDATE ON nl2sql_evaluation_results 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_batch_summary_updated_at 
    BEFORE UPDATE ON nl2sql_evaluation_batch_summary 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_evaluator_configs_updated_at 
    BEFORE UPDATE ON nl2sql_evaluator_configs 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 添加表注释
COMMENT ON TABLE nl2sql_evaluation_results IS 'NL2SQL评估结果详细记录表';
COMMENT ON TABLE nl2sql_evaluation_batch_summary IS 'NL2SQL评估批次汇总统计表';
COMMENT ON TABLE nl2sql_evaluator_configs IS 'NL2SQL评估器配置表';

-- 添加列注释
COMMENT ON COLUMN nl2sql_evaluation_results.evaluation_batch_id IS '评估批次ID，用于关联同一批次的评估';
COMMENT ON COLUMN nl2sql_evaluation_results.source_record_id IS '原始记录ID，关联到text2sql_evaluation_records表';
COMMENT ON COLUMN nl2sql_evaluation_results.exact_match_score IS '精确匹配分数，范围0-1';
COMMENT ON COLUMN nl2sql_evaluation_results.execution_accuracy_score IS '执行准确性分数，范围0-1';
COMMENT ON COLUMN nl2sql_evaluation_results.result_similarity_score IS '结果集相似度分数，范围0-1';
COMMENT ON COLUMN nl2sql_evaluation_results.overall_score IS '综合评估分数，范围0-1';