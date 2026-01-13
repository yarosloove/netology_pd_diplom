from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from .models import Order, OrderItem
from .serializers import SupplierOrderSerializer


class IsSupplier(permissions.BasePermission):
    """Разрешение только для поставщиков"""

    def has_permission(self, request, view):
        return request.user.is_authenticated and hasattr(request.user, 'type') and request.user.type == 'shop'


class SupplierOrderViewSet(viewsets.ReadOnlyModelViewSet):

    """API для поставщиков - просмотр заказов"""

    permission_classes = [permissions.IsAuthenticated, IsSupplier]
    serializer_class = SupplierOrderSerializer

    def get_queryset(self):

        """Возвращает заказы, содержащие товары магазина текущего пользователя"""

        user = self.request.user

        try:
            shop = user.shop
        except:
            return Order.objects.none()

        return Order.objects.filter(
            items__product_info__shop=shop
        ).distinct().prefetch_related(
            'items__product_info__product',
            'items__product_info__shop',
            'user'
        ).order_by('-created_at')

    @action(detail=True, methods=['get'], url_path='details')
    def order_details(self, request, pk=None):

        """Детальная информация о заказе"""

        try:
            order = self.get_object()
            user = request.user

            try:
                shop = user.shop
            except:
                return Response(
                    {'error': 'Магазин не найден'},
                    status=status.HTTP_404_NOT_FOUND
                )

            order_items = OrderItem.objects.filter(
                order=order,
                product_info__shop=shop
            ).select_related(
                'product_info__product',
                'product_info__shop'
            )

            if not order_items.exists():
                return Response(
                    {'error': 'В этом заказе нет товаров вашего магазина'},
                    status=status.HTTP_404_NOT_FOUND
                )

            items_data = []
            for item in order_items:
                items_data.append({
                    'id': item.id,
                    'product_name': item.product_info.product.name,
                    'quantity': item.quantity,
                    'price': float(item.price),
                    'total_price': float(item.total_price),
                    'product_id': item.product_info.product.id,
                })

            response_data = {
                'order_id': order.id,
                'status': order.status,
                'created_at': order.created_at,
                'customer_email': order.user.email,
                'customer_name': f"{order.user.first_name or ''} {order.user.last_name or ''}".strip() or order.user.email,
                'total_price': sum(float(item.total_price) for item in order_items),
                'total_items': sum(item.quantity for item in order_items),
                'items': items_data,
            }

            return Response(response_data)

        except Order.DoesNotExist:
            return Response(
                {'error': 'Заказ не найден'},
                status=status.HTTP_404_NOT_FOUND
            )


class SupplierOrderStatisticsViewSet(viewsets.ViewSet):

    """Статистика для поставщика"""

    permission_classes = [permissions.IsAuthenticated, IsSupplier]

    def list(self, request):

        """Получение статистики по заказам"""

        user = request.user

        try:
            shop = user.shop
        except:
            return Response(
                {'error': 'Магазин не найден'},
                status=status.HTTP_404_NOT_FOUND
            )


        order_items = OrderItem.objects.filter(
            product_info__shop=shop
        ).select_related('order')


        total_orders = Order.objects.filter(
            items__product_info__shop=shop
        ).distinct().count()

        total_revenue = sum(item.total_price for item in order_items)
        total_items_sold = sum(item.quantity for item in order_items)

        return Response({
            'shop': {
                'id': shop.id,
                'name': shop.name,
            },
            'statistics': {
                'total_orders': total_orders,
                'total_revenue': float(total_revenue),
                'total_items_sold': total_items_sold,
            }
        })


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, IsSupplier])
def update_order_status_api(request, order_id):

    """API для обновления статуса заказа"""


    try:
        user = request.user

        try:
            shop = user.shop
        except:
            return Response(
                {'error': 'Магазин не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            order = Order.objects.get(id=order_id)
        except Order.DoesNotExist:
            return Response(
                {'error': 'Заказ не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

        order_items = OrderItem.objects.filter(
            order=order,
            product_info__shop=shop
        )

        if not order_items.exists():
            return Response(
                {'error': 'В этом заказе нет товаров вашего магазина'},
                status=status.HTTP_403_FORBIDDEN
            )

        new_status = request.data.get('status')
        if not new_status:
            return Response(
                {'error': 'Поле "status" обязательно'},
                status=status.HTTP_400_BAD_REQUEST
            )

        valid_statuses = dict(Order.STATUS_CHOICES).keys()
        if new_status not in valid_statuses:
            return Response(
                {'error': f'Неверный статус. Допустимые статусы: {list(valid_statuses)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        status_flow = ['new', 'confirmed', 'assembled', 'sent', 'delivered']
        current_index = status_flow.index(order.status) if order.status in status_flow else -1
        new_index = status_flow.index(new_status) if new_status in status_flow else -1

        if current_index != -1 and new_index != -1 and new_index < current_index:
            return Response(
                {'error': 'Нельзя установить предыдущий статус'},
                status=status.HTTP_400_BAD_REQUEST
            )

        old_status = order.status
        order.status = new_status
        order.save()

        print(f"\nИзменение статуса заказа")
        print(f"Заказ: №{order.id}")
        print(f"Пользователь: {user.email}")
        print(f"Магазин: {shop.name}")
        print(f"Старый статус: {old_status}")
        print(f"Новый статус: {new_status}\n")

        return Response({
            'success': True,
            'message': 'Статус заказа обновлен',
            'data': {
                'order_id': order.id,
                'old_status': old_status,
                'new_status': new_status,
                'new_status_display': dict(Order.STATUS_CHOICES).get(new_status, new_status)
            }
        })

    except Exception as e:
        return Response(
            {'error': f'Ошибка при обновлении статуса: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )