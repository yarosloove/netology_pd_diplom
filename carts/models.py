from django.db import models
from django.utils.translation import gettext_lazy as _

from django.contrib.auth import get_user_model

User = get_user_model()

try:
    from products.models import ProductInfo
except ImportError:
    class ProductInfo:
        pass


class Cart(models.Model):
    """Модель корзины пользователя"""
    user = models.OneToOneField(
        User,
        verbose_name=_('Пользователь'),
        related_name='cart',
        on_delete=models.CASCADE,
        help_text=_('Владелец корзины')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата создания')
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('Дата обновления')
    )

    class Meta:
        verbose_name = _('Корзина')
        verbose_name_plural = _('Корзины')
        ordering = ('-created_at',)

    def __str__(self):
        return f'Корзина пользователя {self.user.email}'

    @property
    def total_items(self):
        """Общее количество товаров в корзине"""
        return sum(item.quantity for item in self.items.all())

    @property
    def total_price(self):
        """Общая стоимость товаров в корзине"""
        return sum(item.total_price for item in self.items.all())


class CartItem(models.Model):
    """Элемент корзины"""
    cart = models.ForeignKey(
        Cart,
        verbose_name=_('Корзина'),
        related_name='items',
        on_delete=models.CASCADE,
        help_text=_('Корзина, к которой относится товар')
    )
    product_info = models.ForeignKey(
        ProductInfo,
        verbose_name=_('Товар'),
        related_name='cart_items',
        on_delete=models.CASCADE,
        help_text=_('Товар в корзине')
    )
    quantity = models.PositiveIntegerField(
        verbose_name=_('Количество'),
        default=1,
        help_text=_('Количество товара в корзине')
    )
    added_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата добавления')
    )

    class Meta:
        verbose_name = _('Элемент корзины')
        verbose_name_plural = _('Элементы корзины')
        ordering = ('-added_at',)
        constraints = [
            models.UniqueConstraint(
                fields=['cart', 'product_info'],
                name='unique_cart_product'
            )
        ]

    def __str__(self):
        return f'{self.product_info.product.name} - {self.quantity} шт.'

    @property
    def total_price(self):
        """Общая стоимость элемента"""
        return self.product_info.price * self.quantity

    def save(self, *args, **kwargs):
        """Проверка доступности товара перед сохранением"""
        if self.quantity > self.product_info.quantity:
            raise ValueError(
                f'Запрашиваем количество ({self.quantity}) превышает доступное ({self.product_info.quantity})')
        super().save(*args, **kwargs)
