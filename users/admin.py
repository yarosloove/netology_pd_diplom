from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User, Contact, ConfirmEmailToken


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'first_name', 'last_name', 'type', 'is_staff', 'is_active', 'date_joined')
    list_filter = ('type', 'is_staff', 'is_active', 'date_joined')
    search_fields = ('email', 'first_name', 'last_name', 'company')
    ordering = ('-date_joined',)
    fieldsets = (
        (None, {'fields': ('first_name', 'last_name', 'company', 'position', 'type', 'phone', 'date_of_birth')}),
        (_('Permissions'), {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'type', 'is_staff', 'is_active'),
        }),
    )

    readonly_fields = ('date_joined', 'last_login')


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ('user', 'city', 'street', 'house', 'contact_type')
    list_filter = ('contact_type', 'city')
    search_fields = ('user__email', 'city', 'street', 'phone')
    raw_id_fields = ('user',)


@admin.register(ConfirmEmailToken)
class ConfirmEmailTokenAdmin(admin.ModelAdmin):
    list_display = ('user', 'key', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__email', 'key')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
