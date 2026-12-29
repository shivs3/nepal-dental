from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display
from .models import ChatRoom, ChatMessage


class ChatMessageInline(TabularInline):
    model = ChatMessage
    extra = 0
    fields = ('sender', 'message_type', 'content', 'is_read', 'created_at')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)
    max_num = 20


@admin.register(ChatRoom)
class ChatRoomAdmin(ModelAdmin):
    list_display = ('patient', 'clinic', 'dentist', 'display_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('patient__email', 'patient__first_name', 'clinic__name', 'dentist__full_name')
    readonly_fields = ('id', 'created_at', 'updated_at')
    ordering = ('-created_at',)
    inlines = [ChatMessageInline]

    @display(description=_('Active'), boolean=True)
    def display_active(self, obj):
        return obj.is_active

    actions = ['deactivate_rooms', 'activate_rooms']

    def deactivate_rooms(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f'{queryset.count()} chat room(s) deactivated.')
    deactivate_rooms.short_description = 'Deactivate selected rooms'

    def activate_rooms(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, f'{queryset.count()} chat room(s) activated.')
    activate_rooms.short_description = 'Activate selected rooms'


@admin.register(ChatMessage)
class ChatMessageAdmin(ModelAdmin):
    list_display = ('room', 'sender', 'display_type', 'content_preview', 'display_read', 'created_at')
    list_filter = ('message_type', 'is_read')
    search_fields = ('room__patient__email', 'room__clinic__name', 'sender__email', 'content')
    readonly_fields = ('id', 'created_at', 'updated_at', 'read_at')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'

    @display(description=_('Type'), label={
        'text': 'info',
        'image': 'success',
        'file': 'warning',
    })
    def display_type(self, obj):
        return obj.message_type

    @display(description=_('Read'), boolean=True)
    def display_read(self, obj):
        return obj.is_read

    def content_preview(self, obj):
        return obj.content[:80] + '…' if len(obj.content) > 80 else obj.content
    content_preview.short_description = 'Content'
