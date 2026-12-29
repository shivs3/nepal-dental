from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import display
from .models import Notification, NotificationPreference, PushToken


@admin.register(Notification)
class NotificationAdmin(ModelAdmin):
    list_display = (
        'user', 'title', 'display_type', 'display_read',
        'display_sent_email', 'display_sent_sms', 'display_sent_push', 'created_at',
    )
    list_filter = ('notification_type', 'is_read', 'is_sent_email', 'is_sent_sms', 'is_sent_push')
    search_fields = ('user__email', 'title', 'body')
    readonly_fields = ('id', 'created_at')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'

    fieldsets = (
        (_('Identity'), {'fields': ('id', 'user')}),
        (_('Content'), {'fields': ('title', 'body', 'notification_type', 'data')}),
        (_('Status'), {'fields': ('is_read', 'is_sent_email', 'is_sent_sms', 'is_sent_push')}),
        (_('Timestamp'), {'fields': ('created_at',)}),
    )

    actions = ['mark_as_read', 'mark_as_unread']

    @display(description=_('Type'), label={
        'appointment': 'info',
        'payment': 'success',
        'review': 'warning',
        'system': 'danger',
        'emergency': 'danger',
        'chat': 'info',
        'reminder': 'warning',
    })
    def display_type(self, obj):
        return obj.notification_type

    @display(description=_('Read'), boolean=True)
    def display_read(self, obj):
        return obj.is_read

    @display(description=_('Email'), boolean=True)
    def display_sent_email(self, obj):
        return obj.is_sent_email

    @display(description=_('SMS'), boolean=True)
    def display_sent_sms(self, obj):
        return obj.is_sent_sms

    @display(description=_('Push'), boolean=True)
    def display_sent_push(self, obj):
        return obj.is_sent_push

    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
        self.message_user(request, f'{queryset.count()} notification(s) marked as read.')
    mark_as_read.short_description = 'Mark as read'

    def mark_as_unread(self, request, queryset):
        queryset.update(is_read=False)
        self.message_user(request, f'{queryset.count()} notification(s) marked as unread.')
    mark_as_unread.short_description = 'Mark as unread'


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(ModelAdmin):
    list_display = ('user', 'email_appointment', 'email_payment', 'sms_appointment', 'push_appointment', 'push_emergency')
    search_fields = ('user__email',)

    fieldsets = (
        (_('User'), {'fields': ('user',)}),
        (_('Email Preferences'), {'fields': ('email_appointment', 'email_payment', 'email_review', 'email_system')}),
        (_('SMS Preferences'), {'fields': ('sms_appointment', 'sms_payment', 'sms_emergency')}),
        (_('Push Preferences'), {'fields': ('push_appointment', 'push_payment', 'push_chat', 'push_promotions', 'push_emergency')}),
    )


@admin.register(PushToken)
class PushTokenAdmin(ModelAdmin):
    list_display = ('user', 'platform', 'display_active', 'created_at', 'updated_at')
    list_filter = ('platform', 'is_active')
    search_fields = ('user__email', 'token')
    readonly_fields = ('id', 'created_at', 'updated_at')
    ordering = ('-created_at',)

    @display(description=_('Active'), boolean=True)
    def display_active(self, obj):
        return obj.is_active

    actions = ['deactivate_tokens']

    def deactivate_tokens(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f'{queryset.count()} token(s) deactivated.')
    deactivate_tokens.short_description = 'Deactivate selected tokens'
