
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views_api

router = DefaultRouter()
router.register(r'orders', views_api.SupplierOrderViewSet, basename='supplier-order')

urlpatterns = [
    path('', include(router.urls)),
    path('statistics/', views_api.SupplierOrderStatisticsViewSet.as_view({'get': 'list'}), name='supplier-statistics'),
]