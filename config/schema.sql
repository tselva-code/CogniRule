-- CogniRule PostgreSQL Database Schema
-- Implements FR3.0, FR8.4, FR9.1 requirements

-- ============================================================================
-- Documents Table
-- ============================================================================
CREATE TABLE IF NOT EXISTS documents (
    document_id VARCHAR(100) PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    upload_date TIMESTAMP NOT NULL DEFAULT NOW(),
    source VARCHAR(255) NOT NULL,
    line_of_business VARCHAR(50) NOT NULL,
    version VARCHAR(20) DEFAULT '1.0',
    file_format VARCHAR(10) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    page_count INTEGER,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_documents_lob ON documents(line_of_business);
CREATE INDEX idx_documents_upload_date ON documents(upload_date);

-- ============================================================================
-- Document Segments Table
-- ============================================================================
CREATE TABLE IF NOT EXISTS document_segments (
    segment_id VARCHAR(100) PRIMARY KEY,
    document_id VARCHAR(100) NOT NULL REFERENCES documents(document_id),
    line_of_business VARCHAR(50) NOT NULL,
    title TEXT,
    content TEXT NOT NULL,
    start_page INTEGER,
    end_page INTEGER,
    start_char INTEGER NOT NULL,
    end_char INTEGER NOT NULL,
    confidence_score FLOAT NOT NULL CHECK (confidence_score >= 0 AND confidence_score <= 1),
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_segments_document ON document_segments(document_id);
CREATE INDEX idx_segments_lob ON document_segments(line_of_business);

-- ============================================================================
-- Rules Table (Current Version)
-- ============================================================================
CREATE TABLE IF NOT EXISTS rules (
    rule_id VARCHAR(100) PRIMARY KEY,
    line_of_business VARCHAR(50) NOT NULL,
    rule_type VARCHAR(50) NOT NULL,
    conditions JSONB NOT NULL,
    action JSONB NOT NULL,
    source_text TEXT NOT NULL,
    source_page INTEGER,
    source_document_id VARCHAR(100) REFERENCES documents(document_id),
    
    -- Metadata
    global_confidence_score FLOAT NOT NULL CHECK (global_confidence_score >= 0 AND global_confidence_score <= 1),
    approval_status VARCHAR(50) NOT NULL,
    component_scores JSONB NOT NULL,
    model_version VARCHAR(20) NOT NULL,
    
    -- Approval tracking
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    approved_by VARCHAR(255),
    approved_at TIMESTAMP,
    rejection_reason TEXT,
    
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_rules_lob ON rules(line_of_business);
CREATE INDEX idx_rules_type ON rules(rule_type);
CREATE INDEX idx_rules_status ON rules(approval_status);
CREATE INDEX idx_rules_confidence ON rules(global_confidence_score);
CREATE INDEX idx_rules_source_text ON rules USING gin(to_tsvector('english', source_text));

-- ============================================================================
-- Rule Versions Table (FR8.4: Version Control)
-- ============================================================================
CREATE TABLE IF NOT EXISTS rule_versions (
    version_id SERIAL PRIMARY KEY,
    rule_id VARCHAR(100) NOT NULL,
    version_number INTEGER NOT NULL,
    rule_data JSONB NOT NULL,  -- Complete rule JSON
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    created_by VARCHAR(255),
    change_description TEXT,
    
    UNIQUE(rule_id, version_number)
);

CREATE INDEX idx_rule_versions_rule ON rule_versions(rule_id);

-- ============================================================================
-- Approvals Table (FR10.1: Approval Audit Trail)
-- ============================================================================
CREATE TABLE IF NOT EXISTS approvals (
    approval_id SERIAL PRIMARY KEY,
    rule_id VARCHAR(100) NOT NULL REFERENCES rules(rule_id),
    decision VARCHAR(50) NOT NULL,
    reviewer_id VARCHAR(255) NOT NULL,
    reviewer_name VARCHAR(255) NOT NULL,
    comments TEXT,
    reviewed_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_approvals_rule ON approvals(rule_id);
CREATE INDEX idx_approvals_reviewer ON approvals(reviewer_id);

-- ============================================================================
-- Feedback Table (FR8.3: Model Improvement)
-- ============================================================================
CREATE TABLE IF NOT EXISTS feedback (
    feedback_id VARCHAR(100) PRIMARY KEY,
    rule_id VARCHAR(100) NOT NULL,
    original_rule JSONB NOT NULL,
    corrected_rule JSONB NOT NULL,
    correction_type VARCHAR(100) NOT NULL,
    corrected_by VARCHAR(255) NOT NULL,
    correction_notes TEXT,
    submitted_at TIMESTAMP NOT NULL DEFAULT NOW(),
    incorporated_in_training BOOLEAN DEFAULT FALSE
);

CREATE INDEX idx_feedback_rule ON feedback(rule_id);
CREATE INDEX idx_feedback_type ON feedback(correction_type);

-- ============================================================================
-- Review Queue Table (HITL Management)
-- ============================================================================
CREATE TABLE IF NOT EXISTS review_queue (
    queue_item_id VARCHAR(100) PRIMARY KEY,
    rule_id VARCHAR(100) NOT NULL REFERENCES rules(rule_id),
    reason TEXT NOT NULL,
    priority VARCHAR(20) NOT NULL,
    queued_at TIMESTAMP NOT NULL DEFAULT NOW(),
    assigned_to VARCHAR(255),
    assigned_at TIMESTAMP,
    completed_at TIMESTAMP,
    status VARCHAR(50) DEFAULT 'Pending'
);

CREATE INDEX idx_queue_status ON review_queue(status);
CREATE INDEX idx_queue_priority ON review_queue(priority);
CREATE INDEX idx_queue_assigned ON review_queue(assigned_to);

-- ============================================================================
-- Conflicts Table
-- ============================================================================
CREATE TABLE IF NOT EXISTS conflicts (
    conflict_id VARCHAR(100) PRIMARY KEY,
    conflict_type VARCHAR(50) NOT NULL,
    involved_rules TEXT[] NOT NULL,
    description TEXT NOT NULL,
    severity VARCHAR(20) NOT NULL,
    detected_at TIMESTAMP NOT NULL DEFAULT NOW(),
    resolved BOOLEAN DEFAULT FALSE,
    resolution_notes TEXT
);

CREATE INDEX idx_conflicts_resolved ON conflicts(resolved);

-- ============================================================================
-- Bias Alerts Table (FR10.2: Bias Monitoring)
-- ============================================================================
CREATE TABLE IF NOT EXISTS bias_alerts (
    alert_id VARCHAR(100) PRIMARY KEY,
    rule_id VARCHAR(100),
    source_text TEXT NOT NULL,
    bias_category VARCHAR(50) NOT NULL,
    confidence FLOAT NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    flagged_terms TEXT[] NOT NULL,
    context TEXT NOT NULL,
    detected_at TIMESTAMP NOT NULL DEFAULT NOW(),
    reviewed BOOLEAN DEFAULT FALSE,
    review_outcome VARCHAR(50)
);

CREATE INDEX idx_bias_category ON bias_alerts(bias_category);
CREATE INDEX idx_bias_reviewed ON bias_alerts(reviewed);

-- ============================================================================
-- Audit Log Table (FR9.1: Complete Audit Trail)
-- ============================================================================
CREATE TABLE IF NOT EXISTS audit_log (
    audit_id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL DEFAULT NOW(),
    event_type VARCHAR(100) NOT NULL,
    rule_id VARCHAR(100),
    user_id VARCHAR(255) NOT NULL,
    details JSONB,
    ip_address VARCHAR(45)
);

CREATE INDEX idx_audit_timestamp ON audit_log(timestamp);
CREATE INDEX idx_audit_event ON audit_log(event_type);
CREATE INDEX idx_audit_rule ON audit_log(rule_id);
CREATE INDEX idx_audit_user ON audit_log(user_id);

-- ============================================================================
-- Triggers for updated_at
-- ============================================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_documents_updated_at BEFORE UPDATE ON documents
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_rules_updated_at BEFORE UPDATE ON rules
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
