from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views_api

router = DefaultRouter()
router.register(r'orders', views_api.SupplierOrderViewSet, basename='supplier-order')

urlpatterns = [
    path('', include(router.urls)),
    path('orders/<int:order_id>/update-status/',
         views_api.update_order_status_api,
         name='api-update-order-status'),
]