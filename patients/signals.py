import logging
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

audit_logger = logging.getLogger('AUDIT')

@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    role = 'Администратор' if user.is_staff else 'Пользователь'
    audit_logger.info(f'Пользователь: {user.username} ({role}) | Действие: Вход в систему | Статус: УСПЕШНО')

@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    if user:
        audit_logger.info(f'Пользователь: {user.username} | Действие: Выход из системы | Статус: УСПЕШНО')

@receiver(user_login_failed)
def log_user_login_failed(sender, credentials, request, **kwargs):
    username = credentials.get('username', 'неизвестно')
    audit_logger.warning(f'Пользователь: {username} | Действие: Попытка входа в систему | Статус: ОТКАЗ (неверные данные)')