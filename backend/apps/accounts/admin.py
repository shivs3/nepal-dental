from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.core.exceptions import PermissionDenied
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display
from .models import User, OTPVerification, AuditLog


@admin.register(User)
class UserAdmin(ModelAdmin, BaseUserAdmin):
    list_display = ('email', 'full_name', 'display_role', 'display_verified', 'is_active', 'is_staff', 'created_at')
    list_filter = ('role', 'is_verified', 'is_active', 'is_staff', 'created_at')
    search_fields = ('email', 'first_name', 'last_name', 'phone')
    ordering = ('-created_at',)
    readonly_fields = ('id', 'created_at', 'updated_at', 'last_login_ip')
    date_hierarchy = 'created_at'

    fieldsets = (
        (None, {'fields': ('id', 'email', 'password')}),
        (_('Personal Info'), {'fields': ('first_name', 'last_name', 'phone', 'avatar')}),
        (_('Role & Status'), {'fields': ('role', 'is_verified', 'is_phone_verified', 'is_active', 'is_staff', 'is_superuser')}),
        (_('Preferences'), {'fields': ('preferred_language', 'timezone')}),
        (_('Security'), {'fields': ('last_login_ip', 'last_login')}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at')}),
        (_('Permissions'), {'fields': ('groups', 'user_permissions')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'first_name', 'last_name', 'password1', 'password2', 'role'),
        }),
    )

    USERNAME_FIELD = 'email'

    # Only a super admin hands out access, or changes the details someone signs in
    # with: either would open an account, including a patient's medical records.
    SUPERUSER_ONLY = ('email', 'phone', 'password', 'role', 'is_staff', 'is_superuser', 'groups', 'user_permissions')

    def get_readonly_fields(self, request, obj=None):
        fields = tuple(super().get_readonly_fields(request, obj))
        return fields if request.user.is_superuser else fields + self.SUPERUSER_ONLY

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if request.user.is_superuser:
            return fieldsets
        return [(t, {**o, 'fields': tuple(f for f in o['fields'] if f != 'password')}) for t, o in fieldsets]

    def _may_touch(self, request, obj):
        return request.user.is_superuser or obj is None or not (obj.is_staff or obj.is_platform_admin)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and self._may_touch(request, obj)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and self._may_touch(request, obj)

    def user_change_password(self, request, id, form_url=''):
        if not request.user.is_superuser:
            raise PermissionDenied
        return super().user_change_password(request, id, form_url)

    @display(description=_('Role'), label={
        'patient': 'info',
        'clinic_owner': 'success',
        'dentist': 'warning',
        'admin': 'danger',
    })
    def display_role(self, obj):
        return obj.role

    @display(description=_('Verified'), boolean=True)
    def display_verified(self, obj):
        return obj.is_verified


@admin.register(OTPVerification)
class OTPVerificationAdmin(ModelAdmin):
    list_display = ('user', 'otp_type', 'display_used', 'attempts', 'expires_at', 'created_at')
    list_filter = ('otp_type', 'is_used')
    search_fields = ('user__email',)
    ordering = ('-created_at',)
    readonly_fields = ('id', 'created_at', 'updated_at')

    @display(description=_('Used'), boolean=True)
    def display_used(self, obj):
        return obj.is_used


@admin.register(AuditLog)
class AuditLogAdmin(ModelAdmin):
    list_display = ('user', 'action', 'resource_type', 'resource_id', 'ip_address', 'created_at')
    list_filter = ('action', 'resource_type', 'created_at')
    search_fields = ('user__email', 'action', 'resource_id', 'ip_address')
    ordering = ('-created_at',)
    readonly_fields = ('id', 'user', 'action', 'resource_type', 'resource_id', 'ip_address', 'user_agent', 'extra_data', 'created_at', 'updated_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
