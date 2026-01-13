from django.contrib import admin
from .models import Shop, Category, Product, ProductInfo, Parameter, ProductParameter
from django.utils.translation import gettext_lazy as _


@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    list_display = ['name', 'url', 'state', 'get_products_count']
    list_filter = ['state']
    search_fields = ['name', 'url']
    list_editable = ['state']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'get_shops_count']
    list_filter = ['shops']
    search_fields = ['name']
    filter_horizontal = ['shops']

    def get_shops_count(self, obj):
        return obj.shops.count()

    get_shops_count.short_description = _('Магазинов')


class ProductParameterInline(admin.TabularInline):
    model = ProductParameter
    extra = 1


@admin.register(ProductInfo)
class ProductInfoAdmin(admin.ModelAdmin):
    list_display = ['product', 'shop', 'price', 'quantity']
    list_filter = ['shop']
    search_fields = ['product__name', 'model']
    inlines = [ProductParameterInline]
    readonly_fields = []

    def is_available(self, obj):
        return obj.quantity > 0 and obj.shop.state

    is_available.short_description = _('Доступен')
    is_available.boolean = True


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category']
    list_filter = ['category']
    search_fields = ['name', 'description']

    def is_available(self, obj):
        return obj.is_available()

    is_available.short_description = _('В наличии')
    is_available.boolean = True


@admin.register(Parameter)
class ParameterAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']


@admin.register(ProductParameter)
class ProductParameterAdmin(admin.ModelAdmin):
    list_display = ['product_info', 'parameter', 'value']
    list_filter = ['parameter']
    search_fields = ['product_info__product__name', 'parameter__name', 'value']

