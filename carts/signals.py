from django.db.models.signals import post_save
from django.dispatch import receiver
from netology_pd_diplom.carts.models import *
from django.apps import AppConfig


@receiver(post_save, sender=User)
def create_user_cart(sender, instance, created, **kwargs):
    """Создать корзину при регистрации нового пользователя"""
    if created:
        Cart.objects.create(user=instance)


class CartsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'carts'

    def ready(self):
        import carts.signals
