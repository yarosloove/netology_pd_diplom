from rest_framework import serializers
from .models import Cart, CartItem
from products.serializers import ProductInfoSerializer
from products.models import ProductInfo


class CartItemSerializer(serializers.ModelSerializer):
    """Сериализатор элемента корзины"""

    product_info = ProductInfoSerializer(read_only=True)
    product_info_id = serializers.PrimaryKeyRelatedField(
        queryset=ProductInfo.objects.filter(quantity__gt=0, shop__state=True),
        source='product_info',
        write_only=True
    )
    total_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = CartItem
        fields = [
            'id',
            'product_info',
            'product_info_id',
            'quantity',
            'total_price',
            'added_at'
        ]
        read_only_fields = ['added_at']


class CartSerializer(serializers.ModelSerializer):
    """Сериализатор Корзины"""

    items = CartItemSerializer(many=True, read_only=True)
    total_items = serializers.IntegerField(read_only=True)
    total_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())

    class Meta:
        model = Cart
        fields = [
            'id',
            'user',
            'items',
            'total_items',
            'total_price',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
