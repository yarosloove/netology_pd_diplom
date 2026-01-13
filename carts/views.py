from django.shortcuts import render, get_object_or_404, redirect
from users.decorators import buyer_required
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from rest_framework import viewsets, mixins, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Cart, CartItem
from .serializers import CartSerializer, CartItemSerializer
from products.models import ProductInfo, Product

try:
    from orders.models import Order, OrderItem
    from users.models import Contact
except ImportError:

    Order = None
    OrderItem = None
    Contact = None


class CartViewSet(mixins.RetrieveModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """Viewset для корзины"""
    serializer_class = CartSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        """Получить корзину текущего пользователя"""
        cart, created_at = Cart.objects.get_or_create(user=self.request.user)
        return cart

    @action(detail=False, methods=['get'])
    def my_cart(self, request):
        cart = self.get_object()
        serializer = self.get_serializer(cart)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def clear(self, request):
        """Очиститб корзину"""
        cart = self.get_object()
        cart.items.all().delete()
        return Response({'message': 'Корзина очищена'})


class CartItemViewSet(viewsets.ModelViewSet):
    """Viewset для элементов корзины"""

    serializer_class = CartItemSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        cart, created = Cart.objects.get_or_create(user=self.request.user)
        return CartItem.objects.filter(cart=cart).select_related(
            'product_info__product',
            'product_info__shop'
        )

    def perform_create(self, serializer):
        """Создать элемент корзины"""
        cart, created = Cart.objects.get_or_create(user=self.request.user)

        product_info = serializer.validated_data['product_info']
        existing_item = CartItem.objects.filter(
            cart=cart,
            product_info=product_info
        ).first()

        if existing_item:
            existing_item.quantity += serializer.validated_data.get('quantity', 1)
            existing_item.save()
        else:
            serializer.save(cart=cart)

    def update(self, request, *args, **kwargs):
        """Обновить количество товара"""
        instance = self.get_object()

        quantity = request.data.get('quantity')

        if quantity is not None and int(quantity) <= 0:
            instance.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        return super().update(request, *args, **kwargs)

    @action(detail=False, methods=['post'], url_path='add')
    def add_item(self, request):

        """Добавление товара в корзину"""

        product_info_id = request.data.get('product_info_id')
        quantity = request.data.get('quantity', 1)

        if not product_info_id:
            return Response(
                {'error': 'product_info_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            product_info = ProductInfo.objects.get(
                id=product_info_id,
                quantity__gt=0,
                shop__state=True
            )
        except ProductInfo.DoesNotExist:
            return Response(
                {'error': 'Товар не найден или недоступен'},
                status=status.HTTP_404_NOT_FOUND
            )

        if quantity > product_info.quantity:
            return Response(
                {'error': f'Недостаточно товара. Доступно: {product_info.quantity}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        cart, created = Cart.objects.get_or_create(user=request.user)

        cart_item, item_created = CartItem.objects.get_or_create(
            cart=cart,
            product_info=product_info,
            defaults={'quantity': quantity}
        )

        if not item_created:
            new_quantity = cart_item.quantity + quantity
            if new_quantity > product_info.quantity:
                return Response(
                    {
                        'error': f'Недостаточно товара. Всего в корзине: {cart_item.quantity}, доступно: {product_info.quantity}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            cart_item.quantity = new_quantity
            cart_item.save()

        serializer = CartItemSerializer(cart_item)
        return Response({
            'success': True,
            'message': 'Товар добавлен в корзину',
            'data': serializer.data
        }, status=status.HTTP_201_CREATED)

@login_required
@buyer_required
def cart_view(request):
    """Отображение корзины фронт"""
    cart, created = Cart.objects.get_or_create(user=request.user)
    cart_items = cart.items.select_related(
        'product_info__product',
        'product_info__shop'
    ).all()

    user_contacts = []
    if Contact:
        user_contacts = Contact.objects.filter(user=request.user)

    context = {
        'cart': cart,
        'cart_items': cart_items,
        'user_contacts': user_contacts,
    }
    return render(request, 'carts/cart.html', context)


@login_required
@buyer_required
def add_to_cart_view(request, product_id):
    """Добавить товар в корзину по product_id"""

    from products.models import Product
    product = get_object_or_404(Product, id=product_id)

    print(f"DEBUG: Найден товар ID={product_id}: {product.name}")

    product_info = ProductInfo.objects.filter(
        product=product,
        quantity__gt=0,
        shop__state=True
    ).order_by('price').first()

    if not product_info:
        messages.error(request, f'Товар "{product.name}" временно недоступен')
        return redirect('buyer-catalog')

    cart, created = Cart.objects.get_or_create(user=request.user)

    quantity = int(request.POST.get('quantity', 1))

    if quantity > product_info.quantity:
        messages.error(request, f'Недостаточно товара на складе. Доступно: {product_info.quantity}')
        return redirect('buyer-catalog')

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product_info=product_info,
        defaults={'quantity': quantity}
    )

    if not created:
        new_quantity = cart_item.quantity + quantity
        if new_quantity > product_info.quantity:
            messages.error(request, f'Недостаточно товара на складе')
        else:
            cart_item.quantity = new_quantity
            cart_item.save()
            messages.success(request, f'Товар добавлен в корзину')

    return redirect('buyer-cart')

@login_required
def update_cart_item_view(request, item_id):
    """Обновить количество товара в корзине"""
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)

    quantity = int(request.POST.get('quantity', 1))

    if quantity <= 0:
        cart_item.delete()
        messages.success(request, 'Товар удален из корзины')
    elif quantity > cart_item.product_info.quantity:
        messages.error(request, f'Недостаточно товара на складе. Доступно: {cart_item.product_info.quantity}')
    else:
        cart_item.quantity = quantity
        cart_item.save()
        messages.success(request, 'Количество обновлено')

    return redirect('buyer-cart')

@login_required
def remove_from_cart_view(request, item_id):
    """Удалить товар из корзины"""
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    cart_item.delete()
    messages.success(request, 'Товар удален из корзины')
    return redirect('buyer-cart')


@login_required
def clear_cart_view(request):
    """Очистить корзину"""
    cart = get_object_or_404(Cart, user=request.user)
    cart.items.all().delete()
    messages.success(request, 'Корзина очищена')
    return redirect('buyer-cart')
