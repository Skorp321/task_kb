# 🎯 Демонстрация работы системы

## ✅ Статус развертывания

Все Docker контейнеры успешно запущены и работают:

- **Streamlit приложение**: http://localhost:8501 ✅
- **PostgreSQL**: localhost:5432 ✅  
- **OpenLDAP**: localhost:389 ✅
- **phpLDAPadmin**: http://localhost:8080 ✅

## 🔑 Тестовые пользователи

| Пользователь | Пароль | Описание |
|-------------|--------|----------|
| **testuser1** | password123 | Основной тестовый пользователь |
| **testuser2** | password123 | Второй тестовый пользователь |
| **admin** | admin123 | Администратор системы |
| **manager** | manager123 | Менеджер проекта |

## 🎬 Сценарий демонстрации

### 1. Первый вход в систему
1. Откройте http://localhost:8501
2. Войдите как **testuser1** / **password123**
3. Убедитесь, что сессия создана успешно
4. Проверьте информацию о сессии в разделе "Профиль"

### 2. Тестирование ограничения сессий
1. Откройте **новое окно браузера** (или инкогнито)
2. Перейдите на http://localhost:8501
3. Войдите как **testuser1** / **password123** снова
4. Вернитесь к первому окну и обновите страницу
5. **Результат**: Первая сессия должна быть завершена, появится сообщение об истечении сессии

### 3. Проверка базы данных
1. Откройте phpLDAPadmin: http://localhost:8080
2. Войдите как admin / admin123
3. Просмотрите структуру LDAP: dc=demo,dc=local → ou=users
4. Убедитесь, что тестовые пользователи созданы

### 4. Мониторинг сессий
1. В Streamlit приложении перейдите в раздел "Профиль"
2. Просмотрите активные сессии пользователя
3. В разделе "Безопасность" попробуйте завершить все сессии

## 🔍 Проверка работы системы

### Проверка базы данных PostgreSQL
```bash
# Подключение к базе данных
docker-compose exec postgres psql -U postgres -d streamlit_sessions

# Просмотр активных сессий
SELECT username, session_id, created_at, last_activity, ip_address, is_active 
FROM user_sessions 
WHERE is_active = TRUE;

# Выход из psql
\q
```

### Проверка LDAP сервера
```bash
# Поиск пользователей в LDAP
docker-compose exec ldap ldapsearch -x -H ldap://localhost -b "dc=demo,dc=local" -D "cn=admin,dc=demo,dc=local" -w admin123 "(objectClass=person)"
```

### Просмотр логов
```bash
# Логи Streamlit приложения
docker-compose logs -f streamlit

# Логи всех сервисов
docker-compose logs -f

# Логи конкретного сервиса
docker-compose logs -f postgres
docker-compose logs -f ldap
```

## 🎯 Ключевые функции для демонстрации

### ✅ Ограничение сессий
- **Одна активная сессия на пользователя**
- **Автоматическое завершение старых сессий**
- **Проверка при каждом запросе**

### ✅ Безопасность
- **LDAP аутентификация**
- **Таймаут сессий (1 час)**
- **Логирование всех действий**
- **Проверка IP адресов**

### ✅ Управление
- **Просмотр активных сессий**
- **Ручное завершение сессий**
- **Автоматическая очистка старых данных**

## 🐛 Устранение проблем

### Если приложение не открывается
```bash
# Проверка статуса контейнеров
docker-compose ps

# Перезапуск приложения
docker-compose restart streamlit

# Просмотр логов ошибок
docker-compose logs streamlit
```

### Если LDAP не работает
```bash
# Проверка LDAP сервера
docker-compose exec ldap ldapsearch -x -H ldap://localhost -b "dc=demo,dc=local" -D "cn=admin,dc=demo,dc=local" -w admin123

# Перезапуск LDAP
docker-compose restart ldap
```

### Если база данных недоступна
```bash
# Проверка PostgreSQL
docker-compose exec postgres pg_isready -U postgres

# Перезапуск базы данных
docker-compose restart postgres
```

## 📊 Мониторинг производительности

### Использование ресурсов
```bash
# Статистика контейнеров
docker stats

# Использование диска
docker system df
```

### Проверка здоровья сервисов
```bash
# Статус всех сервисов
docker-compose ps

# Health checks
docker inspect streamlit_postgres | grep -A 10 Health
docker inspect streamlit_ldap | grep -A 10 Health
```

## 🎉 Заключение

Система успешно демонстрирует:

1. **LDAP авторизацию** в Streamlit приложении
2. **Ограничение активных сессий** одним на пользователя
3. **Автоматическое завершение** старых сессий при входе с нового места
4. **Надежное хранение** данных сессий в PostgreSQL
5. **Полную контейнеризацию** всех сервисов

Все компоненты работают в изолированной Docker среде и готовы к использованию в продакшене.

