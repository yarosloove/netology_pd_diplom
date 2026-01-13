from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import CheckConstraint, UniqueConstraint, Min
from django.utils.translation import gettext_lazy as _

try:
    from users.models import User
except ImportError:
    User = get_user_model()


class Shop(models.Model):
    """Модель магазина"""

    name = models.CharField(
        max_length=100,
        verbose_name='Название',
        db_index=True,
        help_text=_('Название магазина')
    )
    url = models.URLField(
        verbose_name='Ссылка',
        null=True,
        blank=True,
        help_text=_('URL адрес магазина')
    )
    user = models.OneToOneField(
        User,
        verbose_name='Пользователь',
        related_name='shop',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        help_text=_('Пользователь магазина')
    )
    state = models.BooleanField(
        verbose_name='Статус получения заказа',
        default=True,
        help_text=_('Принимает ли магазин заказы')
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
        verbose_name = 'Магазин'
        verbose_name_plural = 'Список магазинов'
        ordering = ('-name',)
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['state']),
        ]
        constraints = [
            CheckConstraint(
                condition=models.Q(state__in=[True, False]),
                name='valid_shop_state'
            )
        ]

    objects = models.Manager()

    def __str__(self):
        return self.name

    @property
    def is_accepting_orders(self):
        """Проверяет статус заказа"""
        return self.state

    def get_products_count(self):
        """Получить количество товара в магазине"""
        return self.product_infos.filter(quantity__gt=0).count()


class Category(models.Model):
    """Модель категории товаров. Категории связаны с магазинами через m2m"""
    name = models.CharField(
        max_length=100,
        verbose_name='Название категории',
        db_index=True,
        help_text=_('Название категории товаров')
    )
    shops = models.ManyToManyField(
        Shop,
        verbose_name='Магазины',
        related_name='categories',
        blank=True,
        help_text=_('Магазины с категориями')
    )

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Список категорий'
        ordering = ('-name',)
        indexes = [
            models.Index(fields=['name'])
        ]

    def __str__(self):
        return self.name

    def get_active_shops(self):
        return Shop.objects.filter(
            categories=self,
            state=True
        )


class Product(models.Model):
    """Общее описание товара"""
    name = models.CharField(
        max_length=255,
        verbose_name=_('Название'),
        db_index=True,
        help_text=_('Название товара')
    )
    category = models.ForeignKey(
        Category,
        verbose_name=_('Категория'),
        related_name='products',
        on_delete=models.CASCADE,
        help_text=_('Категория товара')
    )
    description = models.TextField(
        verbose_name=_('Описание товара'),
        blank=True,
        help_text=_('Подробное описание товара')
    )

    class Meta:
        verbose_name = _('Товар')
        verbose_name_plural = _('Товары')
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['category'])
        ]

    def __str__(self):
        return self.name

    def get_available_shops(self):
        return Shop.objects.filter(
            product_infos__product=self,
            product_infos__quantity__gt=0,
            state=True).distinct()

    def get_min_price(self):
        from django.db.models import Min
        result = self.product_infos.filter(
            quantity__gt=0,
            shop__state=True
        ).aggregate(min_price=Min('price'))
        return result['min_price'] or 0

    def is_available(self):
        return self.product_infos.filter(
            quantity__gt=0,
            shop__state=True
        ).exists()


class ProductInfo(models.Model):
    """Получить информацию о товаре"""
    product = models.ForeignKey(
        Product,
        verbose_name=_('Товар'),
        related_name='product_infos',
        on_delete=models.CASCADE,
        help_text=_('Ссылка на товар')
    )
    shop = models.ForeignKey(
        Shop,
        verbose_name=_('Магазин'),
        related_name='product_infos',
        on_delete=models.CASCADE,
        help_text=_('Магазин, в котором продается товар')
    )
    external_id = models.PositiveIntegerField(
        verbose_name=_('Внешний ID'),
        help_text=_('ID товара во внешней системе магазина')
    )
    model = models.CharField(
        max_length=100,
        verbose_name=_('Модель'),
        blank=True,
        help_text=_('Модель товара')
    )
    quantity = models.PositiveIntegerField(
        verbose_name=_('Количество'),
        validators=[MinValueValidator(0)],
        help_text=_('Количество товара в наличии')
    )
    price = models.DecimalField(
        verbose_name=_('Цена'),
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text=_('Цена товара в магазине')
    )
    price_rrc = models.DecimalField(
        verbose_name=_('Рекомендуемая розничная цена'),
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text=_('Рекомендуемая розничная цена')
    )

    objects = models.Manager()

    class Meta:
        verbose_name = _('Информация о товаре')
        verbose_name_plural = _('Информация о товарах')
        ordering = ['product__name', 'shop__name']
        constraints = [
            UniqueConstraint(
                fields=['product', 'shop', 'external_id'],
                name='unique_product_shop_external'
            ),
            UniqueConstraint(
                fields=['product', 'shop'],
                name='unique_product_shop'
            ),
            CheckConstraint(
                condition=models.Q(quantity__gte=0),
                name='quantity_not_negative'
            ),
            CheckConstraint(
                condition=models.Q(price__gte=0),
                name='price_not_negative'
            ),
        ]
        indexes = [
            models.Index(fields=['product', 'shop']),
            models.Index(fields=['external_id']),
            models.Index(fields=['price']),
            models.Index(fields=['quantity']),
        ]

    def __str__(self):
        return f'{self.product.name} - {self.shop.name}'

    @property
    def is_available(self):
        return self.shop and self.quantity > 0 and self.shop.state

    def decrease_quantity(self, amount):
        if self.quantity >= amount:
            self.quantity -= amount
            self.save()
            return True
        return False

    def increase_quantity(self, amount):
        self.quantity += amount
        self.save()
        return True


class Parameter(models.Model):
    """Модель параметра товара"""
    name = models.CharField(
        max_length=100,
        verbose_name=_('Параметр'),
        unique=True,
        help_text=_('Название параметра')
    )
    objects = models.Manager()

    class Meta:
        verbose_name = _('Параметр')
        verbose_name_plural = _('Параметры')
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
        ]

    def __str__(self):
        return self.name


class ProductParameter(models.Model):
    """Модель связи товара с параметрами"""
    product_info = models.ForeignKey(
        ProductInfo,
        verbose_name=_('Информация о товаре'),
        related_name='product_parameters',
        on_delete=models.CASCADE,
        help_text=_('Ссылка на информацию о товаре')
    )
    parameter = models.ForeignKey(
        Parameter,
        verbose_name=_('Параметр'),
        related_name='product_parameters',
        on_delete=models.CASCADE,
        help_text=_('Ссылка на параметр')
    )
    value = models.CharField(
        max_length=100,
        verbose_name=_('Значение'),
        help_text=_('Значение параметра для товара')
    )

    objects = models.Manager()

    class Meta:
        verbose_name = _('Параметр товара')
        verbose_name_plural = _('Параметры товара')
        ordering = ['parameter__name']
        constraints = [
            UniqueConstraint(
                fields=['product_info', 'parameter'],
                name='unique_product_parameter'
            )
        ]
        indexes = [
            models.Index(fields=['product_info', 'parameter']),
        ]

    def __str__(self):
        return f'{self.parameter.name}: {self.value}'

    def get_min_price(self):
        """Возвращает минимальную цену товара среди всех магазинов"""
        min_price = self.productinfos.filter(
            quantity__gt=0,
            shop__state=True
        ).aggregate(min_price=Min('price'))['min_price']

        return min_price or 0

    def is_available(self):
        """Проверяет, есть ли товар в наличии"""
        return self.productinfos.filter(
            quantity__gt=0,
            shop__state=True
        ).exists()


def get_order_count(self):
    """Получить количество заказов для магазина"""
    from orders.models import OrderItem
    return OrderItem.objects.filter(
        product_info__shop=self
    ).values('order').distinct().count()
