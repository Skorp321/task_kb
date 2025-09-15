#!/usr/bin/env python3
"""
Простой тестовый скрипт для проверки LDAP авторизации
"""

import ldap
import os

def test_simple_auth():
    """Простая проверка авторизации"""
    
    # Настройки
    ldap_server = 'ldap://ldap:389'
    username = 'admin'
    password = 'admin123'
    search_base = 'ou=users,dc=demo,dc=local'
    
    try:
        print(f"🔍 Тестируем авторизацию {username}...")
        
        # Подключение к LDAP
        server = ldap.initialize(ldap_server)
        server.set_option(ldap.OPT_NETWORK_TIMEOUT, 10)
        
        # Привязка администратора для поиска
        server.simple_bind_s('cn=admin,dc=demo,dc=local', 'admin123')
        print("✅ Подключение к LDAP успешно")
        
        # Поиск пользователя
        search_filter = f"(uid={username})"
        result = server.search_s(search_base, ldap.SCOPE_SUBTREE, search_filter, ['uid'])
        
        if not result:
            print("❌ Пользователь не найден")
            return False
        
        print("✅ Пользователь найден")
        user_dn = result[0][0]
        print(f"DN пользователя: {user_dn}")
        
        # Аутентификация пользователя
        server.simple_bind_s(user_dn, password)
        print("✅ Аутентификация успешна!")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

if __name__ == "__main__":
    success = test_simple_auth()
    if success:
        print("\n🎉 Авторизация работает!")
    else:
        print("\n💥 Авторизация не работает!")




