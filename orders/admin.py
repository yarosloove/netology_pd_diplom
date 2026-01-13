from django.contrib import admin
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    """Inline для отображения товаров в заказе"""
    model = OrderItem
    extra = 0
    readonly_fields = ['price', 'total_price_display']
    fields = ['product_info', 'quantity', 'price', 'total_price_display']

    def total_price_display(self, obj):
        if obj and hasattr(obj, 'total_price'):
            return f"{obj.total_price} руб."
        return "0 руб."

    total_price_display.short_description = 'Стоимость'


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """Админка для заказов"""
    list_display = [
        'id', 'user_email', 'status_display', 'contact_info',
        'total_items_display', 'total_price_display', 'created_at'
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['user__email', 'id']
    readonly_fields = ['created_at', 'updated_at', 'total_price_display']
    inlines = [OrderItemInline]
    actions = ['mark_as_confirmed', 'mark_as_sent', 'mark_as_delivered']

    def user_email(self, obj):
        return obj.user.email

    user_email.short_description = 'Пользователь'

    def status_display(self, obj):
        return obj.get_status_display()

    status_display.short_description = 'Статус'

    def contact_info(self, obj):
        if obj.contact:
            return str(obj.contact)
        return 'Не указан'

    contact_info.short_description = 'Контакт'

    def total_items_display(self, obj):
        return obj.total_items

    total_items_display.short_description = 'Товаров'

    def total_price_display(self, obj):
        return f"{obj.total_price} руб."

    total_price_display.short_description = 'Стоимость'

    def mark_as_confirmed(self, request, queryset):
        updated = queryset.update(status='confirmed')
        self.message_user(request, f"{updated} заказов подтверждено")

    mark_as_confirmed.short_description = "Подтвердить выбранные заказы"

    def mark_as_sent(self, request, queryset):
        updated = queryset.update(status='sent')
        self.message_user(request, f"{updated} заказов отправлено")

    mark_as_sent.short_description = "Пометить как отправленные"

    def mark_as_delivered(self, request, queryset):
        updated = queryset.update(status='delivered')
        self.message_user(request, f"{updated} заказов доставлено")

    mark_as_delivered.short_description = "Пометить как доставленные"


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    """Админка для элементов заказа"""
    list_display = [
        'id', 'order_id', 'product_name', 'shop_name',
        'quantity', 'price_display', 'total_price_display'
    ]
    list_filter = ['order__status']
    search_fields = ['order__user__email', 'product_info__product__name']

    def order_id(self, obj):
        return obj.order.id

    order_id.short_description = 'Заказ'

    def product_name(self, obj):
        return obj.product_info.product.name

    product_name.short_description = 'Товар'

    def shop_name(self, obj):
        return obj.product_info.shop.name

    shop_name.short_description = 'Магазин'

    def price_display(self, obj):
        return f"{obj.price} руб."

    price_display.short_description = 'Цена за шт.'

    def total_price_display(self, obj):
        return f"{obj.total_price} руб."

    total_price_display.short_description = 'Стоимость'
