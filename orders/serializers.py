from rest_framework import serializers
from .models import Order, OrderItem
from products.serializers import ProductInfoSerializer
from users.serializers import Contact, ContactSerializer


class OrderItemSerializer(serializers.ModelSerializer):
    """Сериализатор элемента заказа"""

    product_info = ProductInfoSerializer(read_only=True)
    total_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )

    class Meta:
        model = OrderItem
        fields = ['id', 'product_info', 'quantity', 'price', 'total_price']
        read_only_fields = ['price', 'total_price']


class OrderSerializer(serializers.ModelSerializer):
    """Сериализатор заказа"""

    items = OrderItemSerializer(many=True, read_only=True)
    contact = ContactSerializer(read_only=True)
    contact_id = serializers.PrimaryKeyRelatedField(
        queryset=Contact.objects.all(),
        source='contact',
        write_only=True,
        required=False
    )
    total_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )
    total_items = serializers.IntegerField(read_only=True)
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())

    class Meta:
        model = Order
        fields = [
            'id', 'user', 'status', 'contact', 'contact_id',
            'items', 'total_price', 'total_items',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['status', 'created_at', 'updated_at']


class OrderCreateSerializer(serializers.Serializer):
    """Сериализатор для создания заказа из корзины"""

    contact_id = serializers.PrimaryKeyRelatedField(
        queryset=Contact.objects.all(),
        required=True
    )

    def validate_contact_id(self, value):
        """Проверка, что контакт принадлежит пользователю"""
        user = self.context['request'].user
        if value.user != user:
            raise serializers.ValidationError(
                'Контакт не принадлежит текущему пользователю'
            )
        return value


class OrderStatusUpdateSerializer(serializers.Serializer):
    """Сериализатор для обновления статуса заказа"""

    status = serializers.ChoiceField(choices=Order.STATUS_CHOICES)

    def validate_status(self, value):
        """Валидация статуса"""
        valid_transitions = {
            'new': ['confirmed', 'canceled'],
            'confirmed': ['assembled', 'canceled'],
            'assembled': ['sent', 'canceled'],
            'sent': ['delivered', 'canceled'],
            'delivered': [],
            'canceled': [],
        }

        order = self.context.get('order')
        if order and value not in valid_transitions.get(order.status, []):
            raise serializers.ValidationError(
                f'Нельзя изменить статус с {order.status} на {value}'
            )

        return value


class SupplierOrderSerializer(serializers.ModelSerializer):
    """Сериализатор заказов для поставщика"""
    total_price = serializers.SerializerMethodField()
    items_count = serializers.SerializerMethodField()
    customer_email = serializers.EmailField(source='user.email')
    customer_name = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            'id', 'status', 'created_at', 'total_price',
            'items_count', 'customer_email', 'customer_name'
        ]

    def get_total_price(self, obj):
        """Общая сумма за товары этого магазина"""
        user = self.context['request'].user
        if hasattr(user, 'shop'):
            shop_id = user.shop.id
            items = obj.items.filter(product_info__shop_id=shop_id)
            return sum(item.total_price for item in items)
        return 0

    def get_items_count(self, obj):
        """Количество товаров этого магазина в заказе"""
        user = self.context['request'].user
        if hasattr(user, 'shop'):
            shop_id = user.shop.id
            return obj.items.filter(product_info__shop_id=shop_id).count()
        return 0

    def get_customer_name(self, obj):
        """Имя покупателя"""
        if obj.user.first_name and obj.user.last_name:
            return f"{obj.user.first_name} {obj.user.last_name}"
        return obj.user.email


class SupplierOrderItemSerializer(serializers.ModelSerializer):
    """Сериализатор для элементов заказа поставщика"""
    product_name = serializers.CharField(source='product_info.product.name')
    product_id = serializers.IntegerField(source='product_info.product.id')
    price = serializers.DecimalField(source='product_info.price', max_digits=10, decimal_places=2)
    total_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = [
            'id', 'product_name', 'product_id',
            'quantity', 'price', 'total_price'
        ]


class OrderDetailSerializer(serializers.Serializer):
    """Сериализатор деталей заказа для поставщика"""
    order_id = serializers.IntegerField(source='order.id')
    order_status = serializers.CharField(source='order.status')
    order_created = serializers.DateTimeField(source='order.created_at')
    customer_email = serializers.EmailField(source='order.user.email')
    customer_name = serializers.SerializerMethodField()
    customer_phone = serializers.SerializerMethodField()
    total_price = serializers.SerializerMethodField()
    items = SupplierOrderItemSerializer(many=True, source='items')

    def get_customer_name(self, obj):
        """Имя покупателя"""
        order = obj['order']
        if order.user.first_name and order.user.last_name:
            return f"{order.user.first_name} {order.user.last_name}"
        return order.user.email

    def get_customer_phone(self, obj):
        """Телефон покупателя"""
        order = obj['order']
        if hasattr(order, 'contact') and order.contact:
            return order.contact.phone
        return None

    def get_total_price(self, obj):
        """Общая сумма заказа для товаров этого магазина"""
        items = obj['items']
        return sum(item.total_price for item in items)


class SupplierOrderStatusUpdateSerializer(serializers.Serializer):
    """Сериализатор для обновления статуса заказа поставщиком"""
    status = serializers.ChoiceField(choices=Order.STATUS_CHOICES)

    def validate_status(self, value):
        """Валидация статуса"""
        valid_transitions = {
            'new': ['confirmed', 'canceled'],
            'confirmed': ['assembled', 'canceled'],
            'assembled': ['sent', 'canceled'],
            'sent': ['delivered', 'canceled'],
            'delivered': [],
            'canceled': [],
        }

        order = self.context.get('order')
        if order and value not in valid_transitions.get(order.status, []):
            raise serializers.ValidationError(
                f'Нельзя изменить статус с {order.status} на {value}'
            )

        return value
