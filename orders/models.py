from django.db import models
from django.utils.translation import gettext_lazy as _

from django.contrib.auth import get_user_model

User = get_user_model()

try:
    from users.models import Contact
    from products.models import ProductInfo
except ImportError:

    Contact = None
    ProductInfo = None


class Order(models.Model):
    """Модель заказа"""

    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('confirmed', 'Подтвержден'),
        ('assembled', 'Собран'),
        ('sent', 'Отправлен'),
        ('delivered', 'Доставлен'),
        ('canceled', 'Отменен'),
    ]

    user = models.ForeignKey(
        User,
        verbose_name=_('Пользователь'),
        related_name='orders',
        on_delete=models.CASCADE,
        help_text=_('Пользователь, сделавший заказ')
    )
    contact = models.ForeignKey(
        Contact,
        verbose_name=_('Контакт'),
        related_name='orders',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text=_('Контактная информация для доставки')
    )
    status = models.CharField(
        verbose_name=_('Статус'),
        max_length=20,
        choices=STATUS_CHOICES,
        default='new',
        help_text=_('Текущий статус заказа')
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
        verbose_name = _('Заказ')
        verbose_name_plural = _('Заказы')
        ordering = ('-created_at',)
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f'Заказ №{self.id} от {self.user.email}'

    @property
    def total_price(self):
        """Общая стоимость заказа"""
        total = 0
        for item in self.items.all():
            if hasattr(item, 'total_price') and item.total_price is not None:
                total += item.total_price
        return total

    @property
    def total_items(self):
        """Общее количество товаров в заказе"""
        return sum(item.quantity for item in self.items.all())


class OrderItem(models.Model):
    """Элемент заказа"""

    order = models.ForeignKey(
        Order,
        verbose_name=_('Заказ'),
        related_name='items',
        on_delete=models.CASCADE,
        help_text=_('Заказ, к которому относится товар')
    )
    product_info = models.ForeignKey(
        ProductInfo,
        verbose_name=_('Товар'),
        on_delete=models.PROTECT,
        help_text=_('Товар в заказе')
    )
    quantity = models.PositiveIntegerField(
        verbose_name=_('Количество'),
        help_text=_('Количество товара в заказе')
    )
    price = models.DecimalField(
        verbose_name=_('Цена на момент заказа'),
        max_digits=10,
        decimal_places=2,
        help_text=_('Цена товара в момент оформления заказа')
    )

    class Meta:
        verbose_name = _('Элемент заказа')
        verbose_name_plural = _('Элементы заказа')
        constraints = [
            models.UniqueConstraint(
                fields=['order', 'product_info'],
                name='unique_order_product'
            )
        ]

    def __str__(self):
        return f'{self.product_info.product.name} - {self.quantity} шт.'

    @property
    def total_price(self):
        """Общая стоимость элемента заказа"""
        if self.price is not None and self.quantity is not None:
            return self.price * self.quantity
        return 0

    def save(self, *args, **kwargs):
        """Сохранить цену на момент заказа"""
        if not self.price:
            self.price = self.product_info.price
        super().save(*args, **kwargs)
