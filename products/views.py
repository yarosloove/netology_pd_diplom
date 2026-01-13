from django.shortcuts import render, get_object_or_404, redirect
from users.decorators import buyer_required, supplier_required
from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.utils import timezone
from django.contrib.auth import login, authenticate, logout
from orders.models import Order
from carts.models import Cart
from .serializers import *
from django.db.models import F
from decimal import Decimal
from users.forms import RegisterForm, LoginForm, ProfileForm, ContactForm, PasswordChangeForm
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from users.permissions import IsShopUser, IsShopOwner
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, HttpResponse
from users.models import Contact
from products.models import Shop, ProductInfo, Product, Category


class ShopListView(generics.ListAPIView):
    """Список активных магазинов"""
    queryset = Shop.objects.filter(state=True)
    serializer_class = ShopSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


class CategoryListView(generics.ListAPIView):
    """Список категорий"""
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


class ProductListView(generics.ListAPIView):
    """Список товаров с фильтрацией"""
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ['name', 'description']
    filterset_fields = ['category']


class ProductInfoListView(generics.ListAPIView):
    """Список информации о товарах с фильтрацией"""
    serializer_class = ProductInfoSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ['product_name', 'model']

    def get_queryset(self):
        queryset = ProductInfo.objects.filter(
            quantity__gt=0,
            shop__state=True
        ).select_related('product', 'shop')

        shop_id = self.request.query_params.get('shop_id')
        if shop_id:
            queryset = queryset.filter(shop_id=shop_id)

        category_id = self.request.query_params.get('category_id')
        if category_id:
            queryset = queryset.filter(product__category_id=category_id)

        return queryset


"""ФРОНТ"""


def home_view(request):
    """Главная страница с перенаправлением по типам пользователей"""

    if request.user.is_authenticated:
        if request.user.is_shop():
            return redirect('supplier-dashboard')

    shops = Shop.objects.filter(state=True)
    products = Product.objects.all()

    product_infos = ProductInfo.objects.filter(
        quantity__gt=0,
        shop__state=True
    ).select_related('product')

    featured_product_ids = product_infos.values_list('product_id', flat=True).distinct()[:8]
    featured_products = Product.objects.filter(id__in=featured_product_ids)

    latest_shops = shops[:3]
    categories = Category.objects.all()

    context = {
        'featured_products': featured_products,
        'latest_shops': latest_shops,
        'categories': categories,
        'shops_count': shops.count(),
        'products_count': products.count(),
        'categories_count': categories.count(),
        'is_authenticated': request.user.is_authenticated,
    }
    return render(request, 'products/home.html', context)


def shop_list_view(request):
    """Список всех магазинов"""
    shops = Shop.objects.all()

    shops_with_counts = []
    for shop in shops:
        product_count = ProductInfo.objects.filter(
            shop=shop,
            quantity__gt=0
        ).values('product').distinct().count()
        shops_with_counts.append({
            'shop': shop,
            'product_count': product_count
        })

    status = request.GET.get('status', 'all')
    filtered_shops = []
    for item in shops_with_counts:
        if status == 'all' or \
                (status == 'open' and item['shop'].state) or \
                (status == 'closed' and not item['shop'].state):
            filtered_shops.append(item)

    paginator = Paginator(filtered_shops, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    total_shops = shops.count()
    open_shops = shops.filter(state=True).count()
    closed_shops = shops.filter(state=False).count()
    total_products = Product.objects.count()

    context = {
        'shops_with_counts': page_obj,
        'page_obj': page_obj,
        'is_paginated': page_obj.has_other_pages(),
        'total_shops': total_shops,
        'open_shops': open_shops,
        'closed_shops': closed_shops,
        'total_products': total_products,
        'status_filter': status,
    }
    return render(request, 'products/shop_list.html', context)


def shop_detail_view(request, shop_id):
    """Детальная информация о магазине"""
    shop = get_object_or_404(Shop, id=shop_id)

    product_infos = ProductInfo.objects.filter(
        shop=shop,
        quantity__gt=0
    ).select_related('product')[:8]

    products = [pi.product for pi in product_infos]

    product_count = ProductInfo.objects.filter(
        shop=shop,
        quantity__gt=0
    ).values('product').distinct().count()

    context = {
        'shop': shop,
        'products': products,
        'product_count': product_count,
    }
    return render(request, 'products/shop_detail.html', context)


@login_required
def product_list_view(request):
    """Список товаров с фильтрацией и сортировкой"""

    is_supplier = request.user.type == 'shop'

    shop_id = None
    products_list = []
    user_shop = None
    shop_name = None
    shop_state = None

    if is_supplier:
        try:
            shop = request.user.shop
            user_shop = shop
            shop_name = shop.name
            shop_state = shop.state

            product_infos = ProductInfo.objects.filter(
                shop=shop
            ).select_related('product', 'product__category')

            products_list = []
            for pi in product_infos:
                products_list.append({
                    'product': pi.product,
                    'product_info': pi,
                    'min_price': pi.price,
                    'price': pi.price,
                    'quantity': pi.quantity,
                    'shops_count': 1,
                    'is_own_product': True,
                    'is_available': pi.quantity > 0 and pi.shop.state,
                })

        except Shop.DoesNotExist:

            products_list = []
            messages.info(request, "У вас нет магазина. Создайте его в панели управления.")

    else:

        product_infos = ProductInfo.objects.filter(
            quantity__gt=0,
            shop__state=True
        ).select_related('product', 'product__category')

        unique_products = {}
        for pi in product_infos:
            if pi.product_id not in unique_products:
                unique_products[pi.product_id] = {
                    'product': pi.product,
                    'min_price': pi.price,
                    'shops_count': 1,
                    'is_own_product': False,
                    'is_available': True,
                }
            else:
                if pi.price < unique_products[pi.product_id]['min_price']:
                    unique_products[pi.product_id]['min_price'] = pi.price
                unique_products[pi.product_id]['shops_count'] += 1

        products_list = list(unique_products.values())

    search = request.GET.get('search')
    if search and products_list:
        products_list = [p for p in products_list
                         if search.lower() in p['product'].name.lower() or
                         (p['product'].description and search.lower() in p['product'].description.lower())]

    category_id = request.GET.get('category')
    if category_id and products_list:
        products_list = [p for p in products_list
                         if str(p['product'].category_id) == category_id]

    if not is_supplier and products_list:
        selected_shop_id = request.GET.get('shop')
        if selected_shop_id:
            shop_product_ids = ProductInfo.objects.filter(
                shop_id=selected_shop_id,
                quantity__gt=0
            ).values_list('product_id', flat=True)
            products_list = [p for p in products_list
                             if p['product'].id in shop_product_ids]

    sort = request.GET.get('sort')
    if products_list:
        if sort == 'price_asc':
            products_list.sort(key=lambda x: x.get('min_price', x.get('price', 0)))
        elif sort == 'price_desc':
            products_list.sort(key=lambda x: x.get('min_price', x.get('price', 0)), reverse=True)
        elif sort == 'name':
            products_list.sort(key=lambda x: x['product'].name)
        elif sort == 'new':
            products_list.sort(key=lambda x: x['product'].id, reverse=True)
        else:
            products_list.sort(key=lambda x: x['product'].id, reverse=True)

    paginator = Paginator(products_list, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.all()

    if is_supplier:

        shops = []
    else:

        shops = Shop.objects.filter(state=True)

    context = {
        'products_list': page_obj,
        'page_obj': page_obj,
        'is_paginated': page_obj.has_other_pages(),
        'categories': categories,
        'shops': shops,
        'search_query': search,
        'selected_category': category_id,
        'selected_shop': request.GET.get('shop', '') if not is_supplier else '',
        'sort_option': sort,
        'is_supplier': is_supplier,
        'user_type': request.user.type,
        'user_shop': user_shop,
        'shop_name': shop_name,
        'shop_state': shop_state,
    }

    return render(request, 'products/product_list.html', context)


@login_required
def product_detail_view(request, product_id):
    """Детальная информация о товаре"""
    product = get_object_or_404(Product, id=product_id)

    is_supplier = request.user.type == 'shop'

    if is_supplier:

        try:
            shop = request.user.shop

            product_infos = ProductInfo.objects.filter(
                product=product,
                shop=shop
            ).select_related('shop')

            supplier_similar_products = ProductInfo.objects.filter(
                shop=shop,
                product__category=product.category
            ).exclude(product=product).select_related('product')[:4]

        except Shop.DoesNotExist:
            product_infos = ProductInfo.objects.none()
            supplier_similar_products = []

    else:

        product_infos = ProductInfo.objects.filter(
            product=product,
            quantity__gt=0,
            shop__state=True
        ).select_related('shop').order_by('price')

        supplier_similar_products = []

    min_price = product_infos.first().price if product_infos else 0

    if not is_supplier:
        similar_products = Product.objects.filter(
            category=product.category
        ).exclude(id=product_id)

        available_product_ids = ProductInfo.objects.filter(
            product__in=similar_products,
            quantity__gt=0,
            shop__state=True
        ).values_list('product_id', flat=True).distinct()[:4]

        similar_products = similar_products.filter(id__in=available_product_ids)
    else:
        similar_products = []

    if is_supplier:
        is_own_product = product_infos.exists()
        product_info = product_infos.first() if product_infos.exists() else None
    else:
        is_own_product = False
        product_info = None

    context = {
        'product': product,
        'product_infos': product_infos,
        'min_price': min_price,
        'similar_products': similar_products,
        'has_multiple_shops': product_infos.count() > 1,
        'is_supplier': is_supplier,
        'is_own_product': is_own_product,
        'product_info': product_info,
        'supplier_similar_products': supplier_similar_products,
    }

    return render(request, 'products/product_detail.html', context)


def product_search_view(request):
    """Страница поиска товаров"""
    query = request.GET.get('q', '').strip()

    if query:

        products = Product.objects.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query)
        )

        shops = Shop.objects.filter(
            Q(name__icontains=query),
            state=True
        )

        available_product_ids = ProductInfo.objects.filter(
            quantity__gt=0,
            shop__state=True
        ).values_list('product_id', flat=True).distinct()

        products = products.filter(id__in=available_product_ids)
    else:
        products = Product.objects.none()
        shops = Shop.objects.none()

    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'query': query,
        'products': page_obj,
        'page_obj': page_obj,
        'shops': shops,
        'products_count': products.count(),
        'shops_count': shops.count(),
        'total_results': products.count() + shops.count(),
    }
    return render(request, 'products/product_search.html', context)


@login_required
def orders_view(request):
    """Страница заказов пользователя"""

    orders = []

    context = {
        'orders': orders,
    }
    return render(request, 'products/orders.html', context)


def login_view(request):
    """Вход через фронт"""
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            user = authenticate(request, email=email, password=password)

            if user is not None:
                if user.is_active:
                    login(request, user)
                    messages.success(request, f'Добро пожаловать, {user.email}!')
                    return redirect('home')
                else:
                    messages.error(request, 'Аккаунт не активирован. Проверьте email.')
            else:
                messages.error(request, 'Неверный email или пароль.')
    else:
        form = LoginForm()

    return render(request, 'users/login.html', {'form': form})


def logout_view(request):
    """Выход из системы"""
    logout(request)
    messages.success(request, 'Вы успешно вышли из системы.')
    return redirect('home')


def register_view(request):
    """Регистрация через фронт"""
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False

            user.type = form.cleaned_data.get('type', 'buyer')

            user.save()

            from users.models import ConfirmEmailToken
            from users.email_service import send_registration_email

            token = ConfirmEmailToken.objects.create(user=user)

            send_registration_email(user, token)

            request.session['registration_token'] = token.key
            request.session['registration_email'] = user.email

            messages.success(
                request,
                f'Регистрация успешна! Токен для подтверждения: {token.key}'
            )
            return redirect('confirm-email')

    else:
        form = RegisterForm()

    return render(request, 'users/register.html', {'form': form})


@login_required
def profile_view(request):
    """Страница профиля пользователя"""
    template_name = 'users/profile.html'

    recent_orders = Order.objects.filter(
        user=request.user
    ).order_by('-created_at')[:5]

    contacts = Contact.objects.filter(user=request.user)

    try:

        cart = Cart.objects.get(user=request.user)

        cart_items_count = cart.total_items
        cart_total = cart.total_price

    except Cart.DoesNotExist:

        cart = Cart.objects.create(user=request.user)
        cart_items_count = 0
        cart_total = Decimal('0')

    context = {
        'user': request.user,
        'recent_orders': recent_orders,
        'cart': cart,
        'cart_items_count': cart_items_count,
        'cart_total': cart_total,
        'total_orders': Order.objects.filter(user=request.user).count(),
        'completed_orders': Order.objects.filter(
            user=request.user,
            status='completed'
        ).count(),
        'contacts': contacts,
    }

    return render(request, template_name, context)


def cart_context(request):
    """Добавляет информацию о корзине в контекст всех шаблонов"""
    cart = request.session.get('cart', {})
    cart_total_items = sum(item.get('quantity', 1) for item in cart.values())

    return {
        'cart_total_items': cart_total_items,
    }


class SupplierShopView(APIView):
    """Управление магазином поставщика"""

    permission_classes = [IsShopUser]

    def get(self, request):
        """Получить информацию о магазине поставщика"""
        try:
            shop = request.user.shop
            serializer = ShopSerializer(shop)
            return Response(serializer.data)
        except Shop.DoesNotExist:
            return Response(
                {'error': 'Магазин не найден. Свяжитесь с администратором.'},
                status=status.HTTP_404_NOT_FOUND
            )

    def post(self, request):
        """Включить/выключить приём заказов"""
        try:
            shop = request.user.shop
            action = request.data.get('action', 'toggle')

            if action == 'toggle':
                shop.state = not shop.state
            elif action == 'enable':
                shop.state = True
            elif action == 'disable':
                shop.state = False
            else:
                return Response(
                    {'error': 'Неверное действие. Используйте: toggle, enable, disable'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            shop.save()

            return Response({
                'message': f'Приём заказов {"включен" if shop.state else "выключен"}',
                'state': shop.state
            })
        except Shop.DoesNotExist:
            return Response(
                {'error': 'Магазин не найден'},
                status=status.HTTP_404_NOT_FOUND
            )


class SupplierProductsView(APIView):
    """Товары поставщика (магазина)"""

    permission_classes = [IsShopUser]

    def get(self, request):
        """Получить все товары поставщика"""
        try:
            shop = request.user.shop
            products = ProductInfo.objects.filter(shop=shop).select_related('product')
            serializer = ProductInfoSerializer(products, many=True)
            return Response(serializer.data)
        except Shop.DoesNotExist:
            return Response(
                {'error': 'Магазин не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

    def post(self, request):
        """Добавить или обновить товар"""
        try:
            shop = request.user.shop

            if 'shop' in request.data and request.data['shop'] != shop.id:
                return Response(
                    {'error': 'Нельзя добавлять товары в чужой магазин'},
                    status=status.HTTP_403_FORBIDDEN
                )

            external_id = request.data.get('external_id')
            if external_id:
                product_info, created = ProductInfo.objects.update_or_create(
                    shop=shop,
                    external_id=external_id,
                    defaults=request.data
                )
                action = 'обновлен' if not created else 'добавлен'
            else:

                serializer = ProductInfoSerializer(data=request.data)
                serializer.is_valid(raise_exception=True)
                product_info = serializer.save(shop=shop)
                action = 'добавлен'

            return Response({
                'message': f'Товар {action} успешно',
                'product': ProductInfoSerializer(product_info).data
            }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

        except Shop.DoesNotExist:
            return Response(
                {'error': 'Магазин не найден'},
                status=status.HTTP_404_NOT_FOUND
            )


class SupplierProductDetailView(APIView):
    """Управление конкретным товаром поставщика"""

    permission_classes = [IsShopUser, IsShopOwner]

    def get_object(self, pk):
        """Получить товар с проверкой прав"""
        product_info = get_object_or_404(ProductInfo, pk=pk)
        self.check_object_permissions(self.request, product_info)
        return product_info

    def get(self, request, pk):
        """Получить информацию о товаре"""
        product_info = self.get_object(pk)
        serializer = ProductInfoSerializer(product_info)
        return Response(serializer.data)

    def put(self, request, pk):
        """Обновить товар"""
        product_info = self.get_object(pk)
        serializer = ProductInfoSerializer(product_info, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        """Удалить товар"""
        product_info = self.get_object(pk)
        product_info.quantity = 0
        product_info.save()
        return Response({'message': 'Товар удален'})


class SupplierPriceUploadView(APIView):
    """Загрузка прайс-листа магазином YAML файл"""

    permission_classes = [IsShopUser]

    def post(self, request):
        try:
            shop = request.user.shop

            if 'file' not in request.FILES:
                return Response(
                    {'error': 'Файл не найден в запросе'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            file = request.FILES['file']

            if not file.name.endswith(('.yaml', '.yml')):
                return Response(
                    {'error': 'Поддерживаются только YAML файлы (.yaml, .yml)'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            import tempfile
            import os
            import yaml

            with tempfile.NamedTemporaryFile(mode='wb', suffix='.yaml', delete=False) as tmp:
                for chunk in file.chunks():
                    tmp.write(chunk)
                tmp_path = tmp.name

            try:

                with open(tmp_path, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)

                from .import_all import import_shop_from_yaml

                result = import_shop_from_yaml(tmp_path, user=request.user)

                os.unlink(tmp_path)

                return Response({
                    'message': 'Прайс-лист успешно загружен',
                    'shop_id': shop.id,
                    'products_updated': result['count'] if isinstance(result, dict) else 'неизвестно'
                })

            except yaml.YAMLError as e:
                return Response(
                    {'error': f'Ошибка парсинга YAML: {str(e)}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            except Exception as e:
                return Response(
                    {'error': f'Ошибка при импорте: {str(e)}'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

        except Shop.DoesNotExist:
            return Response(
                {'error': 'Магазин не найден'},
                status=status.HTTP_404_NOT_FOUND
            )


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsShopUser])
def supplier_stats_view(request):
    """Статистика для поставщика (магазина)"""
    try:
        shop = request.user.shop

        from django.db.models import Sum, Count
        from orders.models import OrderItem
        from datetime import datetime, timedelta

        products_stats = {
            'total_products': shop.product_infos.count(),
            'available_products': shop.product_infos.filter(quantity__gt=0).count(),
            'out_of_stock': shop.product_infos.filter(quantity=0).count(),
            'total_quantity': shop.product_infos.aggregate(Sum('quantity'))['quantity__sum'] or 0,
        }

        month_ago = timezone.now() - timedelta(days=30)

        order_items = OrderItem.objects.filter(
            product_info__shop=shop,
            order__created_at__gte=month_ago
        )

        orders_stats = {
            'total_orders': order_items.values('order').distinct().count(),
            'total_items_sold': order_items.aggregate(Sum('quantity'))['quantity__sum'] or 0,
            'total_revenue': order_items.aggregate(
                total=Sum(F('quantity') * F('price'))
            )['total'] or 0,
        }

        popular_products = order_items.values(
            'product_info__product__name'
        ).annotate(
            total_sold=Sum('quantity'),
            total_revenue=Sum(F('quantity') * F('price'))
        ).order_by('-total_sold')[:5]

        popular_products_list = []
        for item in popular_products:
            popular_products_list.append({
                'product_name': item['product_info__product__name'],
                'total_sold': item['total_sold'],
                'total_revenue': float(item['total_revenue']) if item['total_revenue'] else 0
            })

        return Response({
            'shop': {
                'id': shop.id,
                'name': shop.name,
                'state': shop.state,
                'created_at': shop.created_at
            },
            'products': products_stats,
            'orders': orders_stats,
            'popular_products': popular_products_list,
        })

    except Shop.DoesNotExist:
        return Response(
            {'error': 'Магазин не найден'},
            status=status.HTTP_404_NOT_FOUND
        )


@login_required
@supplier_required
def supplier_dashboard_view(request):
    """Панель управления поставщика"""
    if request.user.type != 'shop':
        return HttpResponseForbidden("Доступ только для поставщиков")

    try:
        shop = request.user.shop
    except Shop.DoesNotExist:

        shop = Shop.objects.create(
            user=request.user,
            name=request.user.company or f'Магазин {request.user.email}',
            state=True
        )

    from django.db.models import Sum
    from orders.models import OrderItem
    from datetime import datetime, timedelta

    products_stats = {
        'total_products': shop.product_infos.count(),
        'available_products': shop.product_infos.filter(quantity__gt=0).count(),
        'out_of_stock': shop.product_infos.filter(quantity=0).count(),
        'total_quantity': shop.product_infos.aggregate(Sum('quantity'))['quantity__sum'] or 0,
    }

    month_ago = timezone.now() - timedelta(days=30)
    order_items = OrderItem.objects.filter(
        product_info__shop=shop,
        order__created_at__gte=month_ago
    )

    orders_stats = {
        'total_orders': order_items.values('order').distinct().count(),
        'total_items_sold': order_items.aggregate(Sum('quantity'))['quantity__sum'] or 0,
        'total_revenue': order_items.aggregate(
            total=Sum(F('quantity') * F('price'))
        )['total'] or 0,
    }

    popular_products = order_items.values(
        'product_info__product__name'
    ).annotate(
        total_sold=Sum('quantity'),
        total_revenue=Sum(F('quantity') * F('price'))
    ).order_by('-total_sold')[:5]

    context = {
        'shop': shop,
        'stats': {
            'products': products_stats,
            'orders': orders_stats,
            'popular_products': list(popular_products),
        }
    }

    return render(request, 'products/supplier/supplier_dashboard.html', context)


@login_required
def supplier_products_view(request):
    """Товары поставщика"""
    if request.user.type != 'shop':
        return HttpResponseForbidden("Доступ только для поставщиков")

    try:
        shop = request.user.shop
    except Shop.DoesNotExist:
        shop = Shop.objects.create(
            user=request.user,
            name=request.user.company or f'Магазин {request.user.email}',
            state=True
        )

    products = ProductInfo.objects.filter(shop=shop).select_related('product')

    context = {
        'shop': shop,
        'products': products
    }

    return render(request, 'products/supplier/supplier_products.html', context)


@login_required
def supplier_upload_view(request):
    """Загрузка прайс-листа"""
    if request.user.type != 'shop':
        return HttpResponseForbidden("Доступ только для поставщиков")

    return render(request, 'products/supplier/supplier_upload.html')


@login_required
def supplier_toggle_state_view(request):
    """Включение/выключение магазина"""
    if request.user.type != 'shop':
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': 'Только для поставщиков'}, status=403)
        return HttpResponseForbidden("Только для поставщиков")

    try:
        shop = request.user.shop
    except Shop.DoesNotExist:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': 'Магазин не найден'}, status=404)
        messages.error(request, 'Магазин не найден')
        return redirect('supplier-dashboard')

    if request.method == 'POST':
        shop.state = not shop.state
        shop.save()

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'state': shop.state,
                'message': f'Приём заказов {"включен" if shop.state else "выключен"}'
            })

        messages.success(
            request,
            f'Приём заказов {"включен" if shop.state else "выключен"}'
        )

    return redirect('supplier-dashboard')


@login_required
def supplier_add_product_view(request):
    """Добавление товара"""
    if request.user.type != 'shop':
        return HttpResponseForbidden("Доступ только для поставщиков")

    if request.method == 'POST':
        try:
            shop = request.user.shop

            from products.models import Category, Product

            category, _ = Category.objects.get_or_create(
                name='Разное',
                defaults={'name': 'Разное'}
            )

            product, _ = Product.objects.get_or_create(
                name=request.POST.get('name'),
                defaults={
                    'category': category,
                    'description': f'Товар магазина {shop.name}'
                }
            )

            product_info = ProductInfo.objects.create(
                product=product,
                shop=shop,
                external_id=ProductInfo.objects.filter(shop=shop).count() + 1000,
                price=float(request.POST.get('price', 0)),
                quantity=int(request.POST.get('quantity', 0)),
                model=request.POST.get('model', ''),
                price_rrc=float(request.POST.get('price', 0)) * 1.1
            )

            messages.success(request, f'Товар "{product.name}" добавлен')

        except Exception as e:
            messages.error(request, f'Ошибка: {str(e)}')

    return redirect('supplier-products')


@login_required
def supplier_upload_price_view(request):
    """Обработка загрузки прайс-листа"""
    if request.user.type != 'shop':
        return HttpResponseForbidden("Доступ только для поставщиков")

    if request.method == 'POST' and request.FILES.get('file'):
        import tempfile
        import yaml
        import os

        file = request.FILES['file']
        tmp_path = None

        try:

            with tempfile.NamedTemporaryFile(mode='wb', suffix='.yaml', delete=False) as tmp:
                for chunk in file.chunks():
                    tmp.write(chunk)
                tmp_path = tmp.name

            with open(tmp_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            if not data or 'shop' not in data:
                messages.error(request, 'Неверный формат файла: отсутствует информация о магазине')
                if tmp_path and os.path.exists(tmp_path):
                    os.unlink(tmp_path)
                return redirect('supplier-dashboard')

            from .import_all import import_shop_from_yaml
            result = import_shop_from_yaml(tmp_path, user=request.user)

            messages.success(
                request,
                f' Прайс-лист успешно загружен! '
                f'Добавлено товаров: {result.get("imported_count", 0)}, '
                f'Обновлено: {result.get("updated_count", 0)}'
            )

        except yaml.YAMLError as e:
            messages.error(request, f' Ошибка формата YAML: {str(e)}')
        except Exception as e:
            messages.error(request, f' Ошибка при загрузке: {str(e)}')
        finally:

            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except:
                    pass

    return redirect('supplier-dashboard')


def download_yaml_template_view(request):
    """Скачивание шаблона YAML"""
    template = """shop: "Название вашего магазина"
categories:
  - id: 1
    name: "Электроника"
  - id: 2
    name: "Одежда"
  - id: 3
    name: "Книги"

goods:
  - id: 1001
    name: "Смартфон Samsung Galaxy S23"
    category: 1
    price: 79990.00
    price_rrc: 84990.00
    quantity: 15
    model: "SM-S911B"
    parameters:
      color: "черный"
      memory: "256 GB"
      screen: "6.1 inch"

  - id: 1002
    name: "Ноутбук Apple MacBook Air"
    category: 1
    price: 119990.00
    price_rrc: 124990.00
    quantity: 8
    model: "M2 2022"
    parameters:
      processor: "Apple M2"
      ram: "8 GB"
      storage: "256 GB"

  - id: 1003
    name: "Футболка мужская"
    category: 2
    price: 1990.00
    price_rrc: 2490.00
    quantity: 50
    parameters:
      size: "L"
      color: "белый"
      material: "хлопок 100%"

# Инструкция:
# 1. Измените название магазина
# 2. Добавьте свои категории
# 3. Добавьте товары с уникальными id
# 4. Сохраните как .yaml файл
# 5. Загрузите через форму"""

    response = HttpResponse(template, content_type='text/yaml')
    response['Content-Disposition'] = 'attachment; filename="price_template.yaml"'
    return response


@login_required
def confirm_delete_product_view(request, product_id):
    """Подтверждение удаления товара"""
    if request.user.type != 'shop':
        messages.error(request, "Только для поставщиков")
        return redirect('supplier-products')

    try:
        product_info = get_object_or_404(
            ProductInfo,
            id=product_id,
            shop__user=request.user
        )

        if request.method == 'POST':
            product_name = product_info.product.name
            product_info.delete()
            messages.success(request, f'Товар "{product_name}" удален')
            return redirect('supplier-products')

        context = {
            'product': product_info,
            'shop': request.user.shop
        }
        return render(request, 'products/supplier/delete_product.html', context)

    except Exception as e:
        messages.error(request, f'Ошибка: {str(e)}')
        return redirect('supplier-products')


@login_required
def delete_product_view(request, product_id):
    """Удалить товар поставщика"""

    if request.user.type != 'shop':
        messages.error(request, "Только для поставщиков")
        return redirect('supplier-products')

    try:

        product_info = get_object_or_404(
            ProductInfo,
            id=product_id,
            shop__user=request.user
        )

        product_name = product_info.product.name

        product_info.delete()

        messages.success(request, f'Товар "{product_name}" удален')

    except Exception as e:
        messages.error(request, f'Ошибка при удалении: {str(e)}')

    return redirect('supplier-products')


@login_required
def supplier_settings_view(request):
    """Настройки магазина"""
    if request.user.type != 'shop':
        messages.error(request, "Только для поставщиков")
        return redirect('home')

    try:
        shop = request.user.shop
    except Shop.DoesNotExist:

        shop = Shop.objects.create(
            user=request.user,
            name=request.user.company or f'Магазин {request.user.email}',
            state=True
        )

    if request.method == 'POST':
        name = request.POST.get('name')
        url = request.POST.get('url')

        if name:
            shop.name = name
        if url:
            shop.url = url

        shop.save()
        messages.success(request, 'Настройки сохранены')
        return redirect('supplier-settings')

    context = {
        'shop': shop,
    }

    return render(request, 'products/supplier/supplier_settings.html', context)


@login_required
def supplier_orders_view(request):
    """Заказы поставщика (магазина)"""
    if request.user.type != 'shop':
        return HttpResponseForbidden("Доступ только для поставщиков")

    try:
        shop = request.user.shop
    except Shop.DoesNotExist:
        messages.error(request, 'У вас нет магазина')
        return redirect('supplier-dashboard')

    from orders.models import OrderItem

    order_items = OrderItem.objects.filter(
        product_info__shop=shop
    ).select_related(
        'order', 'order__user', 'product_info__product'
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
        'order_count': len(orders_dict),
        'total_revenue': sum(order['total_price'] for order in orders_dict.values())
    }

    return render(request, 'products/supplier/supplier_orders.html', context)


@login_required
def supplier_update_product_view(request, product_id):
    """Обновление товара поставщика через фронтенд"""
    if request.user.type != 'shop':
        return JsonResponse({'error': 'Только для поставщиков'}, status=403)

    try:

        product_info = get_object_or_404(
            ProductInfo,
            id=product_id,
            shop__user=request.user
        )

        if request.method == 'POST':

            product_info.price = float(request.POST.get('price', product_info.price))
            product_info.quantity = int(request.POST.get('quantity', product_info.quantity))
            product_info.model = request.POST.get('model', product_info.model)

            name = request.POST.get('name')
            if name and name != product_info.product.name:
                product_info.product.name = name
                product_info.product.save()

            product_info.save()

            return JsonResponse({
                'success': True,
                'message': 'Товар успешно обновлен',
                'product_id': product_info.id
            })

    except Exception as e:
        return JsonResponse({
            'error': f'Ошибка при обновлении: {str(e)}'
        }, status=500)

    return JsonResponse({'error': 'Метод не поддерживается'}, status=405)
