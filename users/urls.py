from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views


router = DefaultRouter()
router.register(r'users', views.UserViewSet, basename='user')
router.register(r'contacts', views.ContactViewSet, basename='contact')
api_urlpatterns = [
    path('', include(router.urls)),
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('confirm-email/', views.ConfirmEmailView.as_view(), name='confirm-email'),
    path('password-reset/', views.PasswordResetView.as_view(), name='password-reset'),
    path('password-reset-confirm/', views.PasswordResetConfirmView.as_view(),
         name='password-reset-confirm'),
]
frontend_urlpatterns = [
    path('login/', views.login_view, name='frontend-login'),
    path('register/', views.register_view, name='frontend-register'),
    path('logout/', views.logout_view, name='frontend-logout'),
    path('profile/', views.profile_view, name='frontend-profile'),
    path('profile/password/', views.password_change_view, name='frontend-password_change'),
    path('contacts/add/', views.contact_create_view, name='frontend-contact_add'),
    path('contacts/<int:pk>/edit/', views.contact_update_view, name='frontend-contact_edit'),
    path('contacts/<int:pk>/delete/', views.contact_delete_view, name='frontend-contact_delete'),
    path('confirm-email/', views.confirm_email_view, name='frontend-confirm-email'),
]
urlpatterns = [
    path('frontend/', include(frontend_urlpatterns)),
    path('', include(api_urlpatterns)),
    path('register/success/', views.registration_success_view, name='registration-success'),



]
