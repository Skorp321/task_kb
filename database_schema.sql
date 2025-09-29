-- Схема базы данных для управления сессиями пользователей
-- Создание таблицы для хранения активных сессий

CREATE TABLE IF NOT EXISTS user_sessions (
    id SERIAL PRIMARY KEY,
    username VARCHAR(255) NOT NULL,
    session_id VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ip_address INET,
    user_agent TEXT,
    is_active BOOLEAN DEFAULT TRUE
);

-- Индекс для быстрого поиска по username
CREATE INDEX IF NOT EXISTS idx_user_sessions_username ON user_sessions(username);

-- Индекс для быстрого поиска по session_id
CREATE INDEX IF NOT EXISTS idx_user_sessions_session_id ON user_sessions(session_id);

-- Индекс для поиска активных сессий
CREATE INDEX IF NOT EXISTS idx_user_sessions_active ON user_sessions(is_active) WHERE is_active = TRUE;

-- Функция для очистки неактивных сессий (старше 24 часов)
CREATE OR REPLACE FUNCTION cleanup_inactive_sessions()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM user_sessions 
    WHERE last_activity < NOW() - INTERVAL '24 hours' 
    OR (is_active = FALSE AND created_at < NOW() - INTERVAL '1 hour');
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Создание триггера для автоматического обновления last_activity
CREATE OR REPLACE FUNCTION update_last_activity()
RETURNS TRIGGER AS $$
BEGIN
    NEW.last_activity = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Применение триггера к таблице (если нужно автоматическое обновление)
-- CREATE TRIGGER trigger_update_last_activity
--     BEFORE UPDATE ON user_sessions
--     FOR EACH ROW
--     EXECUTE FUNCTION update_last_activity();

-- Таблица для логирования событий сессий
CREATE TABLE IF NOT EXISTS session_logs (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    username VARCHAR(255) NOT NULL,
    event_type VARCHAR(50) NOT NULL, -- 'login', 'logout', 'timeout', 'concurrent_session', 'manual_logout'
    event_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ip_address INET,
    user_agent TEXT,
    details TEXT, -- Дополнительная информация о событии
    session_duration INTEGER -- Длительность сессии в секундах
);

-- Индекс для быстрого поиска по session_id
CREATE INDEX IF NOT EXISTS idx_session_logs_session_id ON session_logs(session_id);

-- Индекс для поиска по типу события
CREATE INDEX IF NOT EXISTS idx_session_logs_event_type ON session_logs(event_type);

-- Индекс для поиска по времени события
CREATE INDEX IF NOT EXISTS idx_session_logs_timestamp ON session_logs(event_timestamp);

-- Функция для логирования событий сессий
CREATE OR REPLACE FUNCTION log_session_event(
    p_session_id VARCHAR(255),
    p_username VARCHAR(255),
    p_event_type VARCHAR(50),
    p_ip_address INET DEFAULT NULL,
    p_user_agent TEXT DEFAULT NULL,
    p_details TEXT DEFAULT NULL,
    p_session_duration INTEGER DEFAULT NULL
)
RETURNS VOID AS $$
BEGIN
    INSERT INTO session_logs (
        session_id, username, event_type, ip_address, 
        user_agent, details, session_duration
    ) VALUES (
        p_session_id, p_username, p_event_type, p_ip_address,
        p_user_agent, p_details, p_session_duration
    );
END;
$$ LANGUAGE plpgsql;

