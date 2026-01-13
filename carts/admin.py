from django.contrib import admin
from .models import Cart, CartItem


class CartItemInline(admin.TabularInline):
    """Inline для отображения товаров в корзине"""
    model = CartItem
    extra = 0
    readonly_fields = ['added_at', 'total_price']
    fields = ['product_info', 'quantity', 'total_price', 'added_at']

    def total_price(self, obj):
        return f"{obj.total_price} руб."

    total_price.short_description = 'Стоимость'


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    """Админка для корзины"""
    list_display = ['id', 'user', 'total_items', 'total_price_display', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__email', 'user__first_name', 'user__last_name']
    readonly_fields = ['created_at', 'updated_at', 'total_items', 'total_price']
    inlines = [CartItemInline]

    def total_price_display(self, obj):
        return f"{obj.total_price} руб."

    total_price_display.short_description = 'Общая стоимость'

    def total_items(self, obj):
        return obj.total_items

    total_items.short_description = 'Товаров'


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    """Админка для элементов корзины"""
    list_display = ['id', 'cart', 'product_name', 'quantity', 'price', 'total_price_display', 'added_at']
    list_filter = ['added_at', 'cart__user']
    search_fields = ['cart__user__email', 'product_info__product__name']
    readonly_fields = ['added_at', 'total_price']

    def product_name(self, obj):
        return obj.product_info.product.name

    product_name.short_description = 'Товар'

    def price(self, obj):
        return f"{obj.product_info.price} руб."

    price.short_description = 'Цена за шт.'

    def total_price_display(self, obj):
        return f"{obj.total_price} руб."

    total_price_display.short_description = 'Стоимость'
