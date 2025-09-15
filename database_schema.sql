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

