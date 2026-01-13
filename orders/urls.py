from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'orders', views.OrderViewSet, basename='order')
router.register(r'order-items', views.OrderItemViewSet, basename='order-item')

urlpatterns = [
    path('', include(router.urls)),
    path('', views.orders_view, name='orders'),
    path('checkout/', views.checkout_view, name='checkout'),
    path('cancel/<int:order_id>/', views.cancel_order_view, name='cancel-order'),
    path('supplier/orders/', views.supplier_orders_view, name='supplier-orders'),
    path('supplier/orders/<int:order_id>/', views.supplier_order_detail_view, name='supplier-order-detail'),
]