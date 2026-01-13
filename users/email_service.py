from django.core.mail import send_mail
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


def send_registration_email(user, token):

    """Отправка email для подтверждения регистрации через Яндекс"""

    try:
        site_name = getattr(settings, 'SITE_NAME', 'YaroslavShop')
        site_url = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000')

        confirm_url = f"{site_url}/confirm-email/?token={token.key}"

        subject = f"Подтверждение регистрации на {site_name}"

        message = f"""
        Уважаемый(ая) {user.first_name or 'пользователь'}!

        Добро пожаловать на {site_name}!

        Для завершения регистрации и активации вашего аккаунта,
        пожалуйста, подтвердите ваш email.

        Ваш токен подтверждения: {token.key}

        Для подтверждения:
        1. Перейдите на страницу подтверждения: {site_url}/confirm-email/
        2. Введите токен: {token.key}

        Или перейдите по прямой ссылке:
        {confirm_url}

        Если вы не регистрировались на нашем сайте,
        пожалуйста, проигнорируйте это письмо.

        С уважением,
        Команда {site_name}
        """

        result = send_mail(
            subject=subject,
            message=message.strip(),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )

        if result == 1:
            logger.info(f"Регистрационное письмо отправлено на {user.email}")
            return True
        else:
            logger.error(f"Ошибка отправки письма на {user.email}")
            return False

    except Exception as e:
        logger.error(f"Ошибка при отправке регистрационного письма: {e}")
        raise


def send_order_confirmation_email(order):

    """Отправка подтверждения заказа покупателю"""

    try:
        site_name = getattr(settings, 'SITE_NAME', 'YaroslavShop')
        site_url = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000')

        subject = f"Подтверждение заказа №{order.id} на {site_name}"

        items_text = ""
        if hasattr(order, 'items') and order.items.exists():
            for item in order.items.all():
                product_name = item.product_info.product.name if hasattr(item.product_info, 'product') else 'Товар'
                items_text += f"• {product_name}: {item.quantity} шт. × {item.price} руб. = {item.total_price} руб.\n"
        else:
            items_text = "Нет товаров в заказе\n"

        delivery_address = "Не указан"
        if hasattr(order, 'contact') and order.contact:
            try:
                delivery_address = order.contact.get_full_address()
            except:
                delivery_address = "Адрес доставки"

        message = f"""
        Уважаемый(ая) {order.user.first_name or order.user.email}!

        Ваш заказ успешно оформлен!

        Детали заказа:
        Номер заказа: {order.id}
        Дата: {order.created_at.strftime('%d.%m.%Y %H:%M') if hasattr(order, 'created_at') else 'Не указана'}
        Статус: {order.get_status_display() if hasattr(order, 'get_status_display') else 'Новый'}

        Состав заказа:
        {items_text}

        Итого к оплате: {order.total_price if hasattr(order, 'total_price') else 0} руб.

        Адрес доставки:
        {delivery_address}

        Вы можете отслеживать статус вашего заказа в личном кабинете:
        {site_url}buyer/orders/

        Спасибо за покупку!

        С уважением,
        Команда {site_name}
        """

        result = send_mail(
            subject=subject,
            message=message.strip(),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[order.user.email],
            fail_silently=False,
        )

        if result == 1:
            logger.info(f"Подтверждение заказа №{order.id} отправлено на {order.user.email}")
            return True
        else:
            logger.error(f"Ошибка отправки подтверждения заказа №{order.id}")
            return False

    except Exception as e:
        logger.error(f"Ошибка при отправке подтверждения заказа: {e}")
        raise


def send_order_to_admin_email(order):

    """Отправка накладной администратору"""

    try:
        site_name = getattr(settings, 'SITE_NAME', 'YaroslavShop')
        site_url = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000')
        admin_email = getattr(settings, 'ADMIN_EMAIL')

        subject = f"Новый заказ №{order.id} на {site_name}"

        items_text = ""
        if hasattr(order, 'items') and order.items.exists():
            for item in order.items.all():
                product_name = item.product_info.product.name if hasattr(item.product_info, 'product') else 'Товар'
                shop_name = item.product_info.shop.name if hasattr(item.product_info, 'shop') else 'Магазин'
                items_text += f"• {product_name} ({shop_name}): {item.quantity} шт. × {item.price} руб.\n"
        else:
            items_text = "Нет товаров в заказе\n"

        user_full_name = order.user.get_full_name() if hasattr(order.user, 'get_full_name') else order.user.email
        user_email = order.user.email if hasattr(order.user, 'email') else 'Не указан'
        user_phone = getattr(order.user, 'phone', 'Не указан')
        user_company = getattr(order.user, 'company', 'Не указана')

        delivery_address = "Не указан"
        delivery_phone = "Не указан"
        if hasattr(order, 'contact') and order.contact:
            try:
                delivery_address = order.contact.get_full_address()
                delivery_phone = getattr(order.contact, 'phone', 'Не указан')
            except:
                pass

        message = f"""
        Поступил новый заказ, требующий обработки.

        ИНФОРМАЦИЯ О ПОКУПАТЕЛЕ:
        Покупатель: {user_full_name}
        Email: {user_email}
        Телефон: {user_phone}
        Компания: {user_company}

        ДЕТАЛИ ЗАКАЗА:
        Номер заказа: {order.id}
        Дата и время: {order.created_at.strftime('%d.%m.%Y %H:%M:%S') if hasattr(order, 'created_at') else 'Не указано'}
        Статус: {order.get_status_display() if hasattr(order, 'get_status_display') else 'Новый'}

        Адрес доставки:
        {delivery_address}
        Телефон: {delivery_phone}

        СОСТАВ ЗАКАЗА:
        {items_text}

        ИТОГО:
        Общая сумма: {getattr(order, 'total_price', 0)} руб.
        Количество позиций: {order.items.count() if hasattr(order, 'items') else 0}
        Общее количество товаров: {getattr(order, 'total_items', 0)}

        ДЕЙСТВИЯ:
        1. Проверить наличие товаров на складах
        2. Подтвердить заказ у покупателя
        3. Обновить статус заказа в системе
        4. Организовать отгрузку

        Ссылка на заказ в админке:
        {site_url}/admin/orders/order/{order.id}/change/
        """

        result = send_mail(
            subject=subject,
            message=message.strip(),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[admin_email],
            fail_silently=False,
        )

        if result == 1:
            logger.info(f"Накладная по заказу №{order.id} отправлена администратору")
            return True
        else:
            logger.error(f"Ошибка отправки накладной №{order.id}")
            return False

    except Exception as e:
        logger.error(f"Ошибка при отправке накладной администратору: {e}")
        raise


def send_password_reset_email(user, token):

    """Отправка email для сброса пароля"""

    try:
        site_name = getattr(settings, 'SITE_NAME', 'YaroslavShop')
        site_url = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000')

        reset_url = f"{site_url}/password-reset/confirm/?token={token.key}"

        subject = f"Сброс пароля на {site_name}"

        message = f"""
        Уважаемый(ая) {user.first_name or 'пользователь'}!

        Вы запросили сброс пароля для вашего аккаунта на {site_name}.

        Для установки нового пароля используйте следующий токен:

        ТОКЕН: {token.key}

        Перейдите по ссылке для сброса пароля:
        {reset_url}

        Или используйте прямую ссылку:
        {site_url}/password-reset/confirm/?token={token.key}

        Если вы не запрашивали сброс пароля,
        пожалуйста, проигнорируйте это письмо.

        С уважением,
        Команда {site_name}
        """

        result = send_mail(
            subject=subject,
            message=message.strip(),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )

        if result == 1:
            logger.info(f"Письмо сброса пароля отправлено на {user.email}")
            return True
        else:
            logger.error(f"Ошибка отправки письма сброса пароля на {user.email}")
            return False

    except Exception as e:
        logger.error(f"Ошибка при отправке письма сброса пароля: {e}")
        raise
