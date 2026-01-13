from django.contrib import admin
from django.urls import path, include
from carts import views as cart_views
from products import views as product_views
from orders import views as order_views
from users import views as user_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', product_views.home_view, name='home'),
    path('password-reset/', user_views.password_reset_view, name='password_reset'),
    path('password-reset/done/', user_views.password_reset_done_view, name='password_reset_done'),
    path('password-reset/confirm/', user_views.password_reset_confirm_view_page,
         name='password_reset_confirm'),
    path('buyer/', include([
        path('catalog/', product_views.product_list_view, name='buyer-catalog'),
        path('product/<int:product_id>/', product_views.product_detail_view, name='buyer-product-detail'),
        path('shops/', product_views.shop_list_view, name='buyer-shops'),
        path('shop/<int:shop_id>/', product_views.shop_detail_view, name='buyer-shop-detail'),
        path('cart/', cart_views.cart_view, name='buyer-cart'),
        path('cart/add/<int:product_id>/', cart_views.add_to_cart_view, name='buyer-add-to-cart'),
        path('cart/add/<int:product_info_id>/', cart_views.add_to_cart_view, name='add-to-cart'),
        path('cart/update/<int:item_id>/', cart_views.update_cart_item_view, name='buyer-update-cart'),
        path('cart/remove/<int:item_id>/', cart_views.remove_from_cart_view, name='buyer-remove-from-cart'),
        path('cart/clear/', cart_views.clear_cart_view, name='buyer-clear-cart'),
        path('orders/', order_views.orders_view, name='buyer-orders'),
        path('checkout/', order_views.checkout_view, name='buyer-checkout'),
        path('order/cancel/<int:order_id>/', order_views.cancel_order_view, name='buyer-cancel-order'),
        path('contacts/add/', user_views.contact_create_view, name='buyer-add-contact'),
        path('contacts/<int:pk>/edit/', user_views.contact_update_view, name='buyer-contact-edit'),
        path('contacts/<int:pk>/delete/', user_views.contact_delete_view, name='buyer-contact-delete'),
    ])),
    path('supplier/', include([
        path('product/update/<int:product_id>/', product_views.supplier_update_product_view,
             name='supplier-update-product'),
        path('product/delete/<int:product_id>/', product_views.delete_product_view, name='supplier-delete-product'),
        path('orders/<int:order_id>/update-status/', order_views.supplier_order_update_status_view,
             name='supplier-order-update-status'),
    ])),
    path('api/', include([
        path('auth/', include('users.urls')),
        path('products/', include('products.urls')),
        path('carts/', include('carts.urls')),
        path('orders/', include('orders.urls')),
        path('supplier/', include('orders.urls_supplier')),
    ]))
]
