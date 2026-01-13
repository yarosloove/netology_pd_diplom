from django.shortcuts import redirect
from users.decorators import buyer_required, supplier_required
from django.contrib import messages
from users.email_service import send_order_confirmation_email, send_order_to_admin_email
from rest_framework import viewsets, mixins, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.shortcuts import get_object_or_404
from .serializers import (
    OrderSerializer, OrderCreateSerializer,
    OrderStatusUpdateSerializer, OrderItemSerializer
)
from carts.models import Cart, CartItem
from users.models import Contact
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import render
from .models import Order, OrderItem
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class IsOwnerOrAdmin(permissions.BasePermission):
    """Разрешение только для владельца или администратора"""

    def has_object_permission(self, request, view, obj):
        return obj.user == request.user or request.user.is_staff


class OrderViewSet(viewsets.ModelViewSet):
    """ViewSet для заказов"""

    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        """Пользователь видит только свои заказы, админ - все"""
        if self.request.user.is_staff:
            return Order.objects.all().prefetch_related(
                'items__product_info__product',
                'items__product_info__shop'
            )
        return Order.objects.filter(user=self.request.user).prefetch_related(
            'items__product_info__product',
            'items__product_info__shop'
        )

    def get_serializer_class(self):
        """Выбор сериализатора в зависимости от действия"""
        if self.action == 'create':
            return OrderCreateSerializer
        elif self.action in ['update_status', 'partial_update']:
            return OrderStatusUpdateSerializer
        return OrderSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """Создание заказа из корзины"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        cart = Cart.objects.filter(user=request.user).first()
        if not cart or not cart.items.exists():
            return Response(
                {'error': 'Корзина пуста'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:

            order = Order.objects.create(
                user=request.user,
                contact=serializer.validated_data['contact_id']
            )

            cart_items = cart.items.select_related('product_info').all()
            order_items = []

            for cart_item in cart_items:

                if cart_item.quantity > cart_item.product_info.quantity:
                    raise serializer.ValidationError(
                        f'Товар "{cart_item.product_info.product.name}" '
                        f'недоступен в количестве {cart_item.quantity}. '
                        f'Доступно: {cart_item.product_info.quantity}'
                    )

                order_item = OrderItem(
                    order=order,
                    product_info=cart_item.product_info,
                    quantity=cart_item.quantity,
                    price=cart_item.product_info.price
                )
                order_items.append(order_item)

                cart_item.product_info.quantity -= cart_item.quantity
                cart_item.product_info.save()

            OrderItem.objects.bulk_create(order_items)

            cart.items.all().delete()

            try:
                send_order_confirmation_email(order)
                send_order_to_admin_email(order)
                logger.info(f"Email отправлены для заказа №{order.id} через API")
            except Exception as email_error:
                logger.error(f"Ошибка отправки email для заказа №{order.id}: {email_error}")

            order_serializer = OrderSerializer(
                order,
                context={'request': request}
            )
            return Response(
                order_serializer.data,
                status=status.HTTP_201_CREATED
            )

        except serializer.ValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Ошибка при создании заказа: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Обновление статуса заказа (для поставщика)"""
        order = self.get_object()

        if not request.user.is_staff and request.user != order.user:
            return Response(
                {'error': 'Нет прав для изменения статуса'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = OrderStatusUpdateSerializer(
            data=request.data,
            context={'order': order}
        )
        serializer.is_valid(raise_exception=True)

        old_status = order.status
        order.status = serializer.validated_data['status']
        order.save()

        if old_status != order.status:
            try:
                send_order_confirmation_email(order)
                logger.info(f"Статус заказа №{order.id} изменен с '{old_status}' на '{order.status}', email отправлен")
            except Exception as email_error:
                logger.error(f"Ошибка отправки email при изменении статуса заказа №{order.id}: {email_error}")

        return Response({
            'status': 'Статус обновлен',
            'old_status': old_status,
            'new_status': order.status
        })

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Отмена заказа пользователем"""
        order = self.get_object()

        if order.user != request.user:
            return Response(
                {'error': 'Нельзя отменить чужой заказ'},
                status=status.HTTP_403_FORBIDDEN
            )

        if order.status not in ['new', 'confirmed']:
            return Response(
                {'error': 'Нельзя отменить заказ в текущем статусе'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():

                for item in order.items.all():
                    item.product_info.quantity += item.quantity
                    item.product_info.save()

                order.status = 'canceled'
                order.save()

                try:
                    send_order_confirmation_email(order)
                    logger.info(f"Заказ №{order.id} отменен, email отправлен покупателю")
                except Exception as email_error:
                    logger.error(f"Ошибка отправки email при отмене заказа №{order.id}: {email_error}")

                return Response({'status': 'Заказ отменен'})

        except Exception as e:
            return Response(
                {'error': f'Ошибка при отмене заказа: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def my_orders(self, request):
        """Получить заказы текущего пользователя"""
        orders = Order.objects.filter(user=request.user).prefetch_related(
            'items__product_info__product'
        )
        serializer = self.get_serializer(orders, many=True)
        return Response(serializer.data)


class OrderItemViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet для элементов заказа (только чтение)"""

    serializer_class = OrderItemSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        """Фильтрация по заказам пользователя"""
        if self.request.user.is_staff:
            return OrderItem.objects.all().select_related(
                'product_info__product',
                'product_info__shop',
                'order'
            )

        return OrderItem.objects.filter(
            order__user=self.request.user
        ).select_related(
            'product_info__product',
            'product_info__shop',
            'order'
        )


@login_required
def orders_view(request):
    """Список заказов пользователя"""
    orders = Order.objects.filter(user=request.user).prefetch_related('items__product_info__product')

    status_colors = {
        'new': 'primary',
        'confirmed': 'info',
        'assembled': 'warning',
        'sent': 'info',
        'delivered': 'success',
        'canceled': 'danger',
    }

    for order in orders:
        order.status_color = status_colors.get(order.status, 'secondary')

    return render(request, 'orders/orders.html', {'orders': orders})


@login_required
@buyer_required
def checkout_view(request):
    """Оформление заказа"""
    cart = get_object_or_404(Cart, user=request.user)
    cart_items = cart.items.all()

    if not cart_items:
        messages.warning(request, 'Корзина пуста')
        return redirect('buyer-cart')

    for item in cart_items:
        if item.quantity > item.product_info.quantity:
            messages.error(request,
                           f'Товар "{item.product_info.product.name}" недоступен в таком количестве')
            return redirect('buyer-cart')

    contacts = Contact.objects.filter(user=request.user)

    if request.method == 'POST':
        contact_id = request.POST.get('contact_id')

        if not contact_id:
            messages.error(request, 'Выберите контакт для доставки')
            return redirect('buyer-checkout')

        contact = get_object_or_404(Contact, id=contact_id, user=request.user)

        try:
            with transaction.atomic():
                order = Order.objects.create(
                    user=request.user,
                    contact=contact,
                    status='new'
                )

                order_items = []
                for cart_item in cart_items:
                    order_item = OrderItem(
                        order=order,
                        product_info=cart_item.product_info,
                        quantity=cart_item.quantity,
                        price=cart_item.product_info.price
                    )
                    order_items.append(order_item)

                    cart_item.product_info.quantity -= cart_item.quantity
                    cart_item.product_info.save()

                OrderItem.objects.bulk_create(order_items)
                cart.items.all().delete()

                try:
                    send_order_confirmation_email(order)
                    send_order_to_admin_email(order)
                    logger.info(f"Email отправлены для заказа №{order.id} через фронтенд")
                except Exception as email_error:
                    logger.error(f"Ошибка отправки email для заказа №{order.id}: {email_error}")

                messages.success(request, f'Заказ №{order.id} успешно оформлен!')
                return redirect('buyer-orders')

        except Exception as e:
            messages.error(request, f'Ошибка при оформлении заказа: {str(e)}')
            return redirect('buyer-checkout')

    context = {
        'cart': cart,
        'cart_items': cart_items,
        'contacts': contacts,
    }
    return render(request, 'orders/checkout.html', context)


@login_required
def cancel_order_view(request, order_id):
    """Отмена заказа"""
    order = get_object_or_404(Order, id=order_id, user=request.user)

    if order.status not in ['new', 'confirmed']:
        messages.error(request, 'Нельзя отменить заказ в текущем статусе')
        return redirect('orders')

    try:
        with transaction.atomic():

            for item in order.items.all():
                item.product_info.quantity += item.quantity
                item.product_info.save()

            order.status = 'canceled'
            order.save()

            try:
                send_order_confirmation_email(order)
                logger.info(f"Заказ №{order.id} отменен через фронтенд, email отправлен покупателю")
            except Exception as email_error:
                logger.error(f"Ошибка отправки email при отмене заказа №{order.id}: {email_error}")

            messages.success(request, 'Заказ отменен')

    except Exception as e:
        messages.error(request, f'Ошибка при отмене заказа: {str(e)}')

    return redirect('buyer-orders')


@login_required
@supplier_required
def supplier_orders_view(request):
    """Заказы поставщика (магазина)"""
    if request.user.type != 'shop':
        return HttpResponseForbidden("Доступ только для поставщиков")

    try:
        shop = request.user.shop
    except:
        return HttpResponseForbidden("У вас нет магазина")

    order_items = OrderItem.objects.filter(
        product_info__shop=shop
    ).select_related(
        'order',
        'order__user',
        'product_info__product'
    ).order_by('-order__created_at')

    orders_dict = {}
    for item in order_items:
        order = item.order
        if order.id not in orders_dict:
            orders_dict[order.id] = {
                'order': order,
                'items': [],
                'total_price': 0,
                'total_items': 0
            }
        orders_dict[order.id]['items'].append(item)
        orders_dict[order.id]['total_price'] += item.total_price
        orders_dict[order.id]['total_items'] += item.quantity

    context = {
        'shop': shop,
        'orders': list(orders_dict.values()),
        'total_orders': len(orders_dict),
        'total_revenue': sum(order['total_price'] for order in orders_dict.values())
    }

    return render(request, 'orders/supplier_orders.html', context)


@login_required
@supplier_required
def supplier_order_detail_view(request, order_id):
    """Детали заказа поставщика фронт"""

    if request.user.type != 'shop':
        return HttpResponseForbidden("Доступ только для поставщиков")

    try:
        shop = request.user.shop

    except Exception as e:

        return HttpResponseForbidden("У вас нет магазина")

    try:
        order = get_object_or_404(Order, id=order_id)

    except Exception as e:

        return HttpResponseForbidden("Заказ не найден")

    order_items = OrderItem.objects.filter(
        order=order,
        product_info__shop=shop
    ).select_related(
        'product_info__product',
        'product_info__shop'
    )

    if not order_items.exists():
        return HttpResponseForbidden("В этом заказе нет товаров вашего магазина")

    status_choices = dict(Order.STATUS_CHOICES)

    status_colors = {
        'new': 'primary',
        'confirmed': 'info',
        'assembled': 'warning',
        'sent': 'info',
        'delivered': 'success',
        'canceled': 'danger',
    }

    total_price = sum(item.total_price for item in order_items)
    total_items = sum(item.quantity for item in order_items)

    order_data = {
        'id': order.id,
        'status': order.status,
        'status_display': status_choices.get(order.status, order.status),
        'status_color': status_colors.get(order.status, 'secondary'),
        'created_at': order.created_at,
        'customer_email': order.user.email,
        'customer_name': f"{order.user.first_name or ''} {order.user.last_name or ''}".strip() or order.user.email,
        'total_price': total_price,
        'total_items': total_items,
        'items': list(order_items),
        'contact': order.contact,
    }

    context = {
        'shop': shop,
        'order': order_data,
        'status_choices': Order.STATUS_CHOICES,
    }

    return render(request, 'orders/supplier_order_detail.html', context)


@login_required
@supplier_required
def supplier_order_update_status_view(request, order_id):
    """Изменение статуса заказа поставщиком"""

    if request.user.type != 'shop':
        return HttpResponseForbidden("Доступ только для поставщиков")

    try:
        shop = request.user.shop
    except:
        return HttpResponseForbidden("У вас нет магазина")

    try:
        order = get_object_or_404(Order, id=order_id)
    except:
        return HttpResponseForbidden("Заказ не найден")

    order_items = OrderItem.objects.filter(
        order=order,
        product_info__shop=shop
    )

    if not order_items.exists():
        return HttpResponseForbidden("В этом заказе нет товаров вашего магазина")

    status_choices = dict(Order.STATUS_CHOICES)
    status_colors = {
        'new': 'primary',
        'confirmed': 'info',
        'assembled': 'warning',
        'sent': 'info',
        'delivered': 'success',
        'canceled': 'danger',
    }

    total_price = sum(item.total_price for item in order_items)
    total_items = sum(item.quantity for item in order_items)

    order_data = {
        'id': order.id,
        'status': order.status,
        'status_display': status_choices.get(order.status, order.status),
        'status_color': status_colors.get(order.status, 'secondary'),
        'created_at': order.created_at,
        'customer_email': order.user.email,
        'customer_name': f"{order.user.first_name or ''} {order.user.last_name or ''}".strip() or order.user.email,
        'total_price': total_price,
        'total_items': total_items,
        'contact': order.contact,
    }

    if request.method == 'POST':
        new_status = request.POST.get('status')
        comment = request.POST.get('comment', '').strip()

        if new_status not in dict(Order.STATUS_CHOICES):
            messages.error(request, 'Неверный статус заказа')
            return redirect('supplier-order-detail', order_id=order.id)

        status_flow = ['new', 'confirmed', 'assembled', 'sent', 'delivered']
        current_index = status_flow.index(order.status) if order.status in status_flow else -1
        new_index = status_flow.index(new_status) if new_status in status_flow else -1

        if current_index == -1 or new_index == -1 or new_index < current_index:
            messages.error(request, 'Нельзя установить предыдущий статус')
            return redirect('supplier-order-update-status', order_id=order.id)

        try:
            with transaction.atomic():
                old_status = order.status
                order.status = new_status
                order.save()

                if old_status != new_status:
                    try:
                        send_order_confirmation_email(order)
                        logger.info(
                            f"Статус заказа №{order.id} изменен поставщиком с '{old_status}' на '{new_status}', email отправлен покупателю")
                    except Exception as email_error:
                        logger.error(f"Ошибка отправки email при изменении статуса заказа №{order.id}: {email_error}")

                messages.success(request, f'Статус заказа изменён на "{status_choices.get(new_status, new_status)}"')

                return redirect('supplier-order-detail', order_id=order.id)

        except Exception as e:
            messages.error(request, f'Ошибка при изменении статуса: {str(e)}')
            return redirect('supplier-order-update-status', order_id=order.id)

    context = {
        'shop': shop,
        'order': order_data,
        'status_choices': Order.STATUS_CHOICES,
    }

    return render(request, 'orders/supplier_order_update_status.html', context)
