from rest_framework import permissions


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Разрешение, позволяющее редактировать объект только его владельцу"""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True

        return obj.user == request.user


class IsShopUser(permissions.BasePermission):
    """Разрешение только для постащиков"""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.type == 'shop'


class IsBuyerUser(permissions.BasePermission):
    """Разрешение только для покупателей"""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.type == 'buyer'


class IsShopOwner(permissions.BasePermission):
    """Проверяет, что пользователь - владелец магазина объекта"""

    def has_object_permission(self, request, view, obj):

        if hasattr(obj, 'user'):
            return obj.user == request.user

        if hasattr(obj, 'shop'):
            return obj.shop.user == request.user

        if hasattr(obj, 'product_info'):
            return obj.product_info.shop.user == request.user

        return False


class IsSupplierOrAdmin(permissions.BasePermission):
    """Для поставщиков или администраторов"""

    def has_permission(self, request, view):
        return request.user.is_authenticated and (
                request.user.type == 'shop' or request.user.is_staff
        )


class CanUpdateOrderStatus(permissions.BasePermission):
    """Проверяет, может ли пользователь обновлять статус заказа"""

    def has_object_permission(self, request, view, obj):

        if request.user.is_staff:
            return True

        if request.user.type == 'shop':
            return obj.items.filter(
                product_info__shop__user=request.user
            ).exists()

        if request.user.type == 'buyer':
            return obj.user == request.user and request.method == 'DELETE'

        return False
