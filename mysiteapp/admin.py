from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User, Message, ProgressUpdate, Meeting, Classroom, Student


class StudentInline(admin.TabularInline):
    model = Student
    extra = 0


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'role', 'classroom', 'is_staff', 'is_superuser']
    list_filter = ['role', 'classroom']
    search_fields = ['username', 'first_name', 'last_name', 'email']
    inlines = [StudentInline]

    fieldsets = BaseUserAdmin.fieldsets + (
        ('School', {'fields': ('role', 'classroom', 'parent_to')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('School', {'fields': ('role', 'classroom')}),
    )

    actions = ['send_message_to_parent']

    @admin.action(description='Send message to selected parents')
    def send_message_to_parent(self, request, queryset):
        sent = 0
        for parent in queryset.filter(role='parent').prefetch_related('children'):
            names = ', '.join(s.name for s in parent.children.all())
            if not names:
                continue
            Message.objects.create(
                sender=request.user,
                receiver=parent,
                content=f"Hello {parent.username}, please check the progress updates for {names}.",
            )
            sent += 1
        if sent:
            messages.success(request, f'Message sent to {sent} parent(s).')
        else:
            messages.warning(request, 'No selected parents have a student linked.')


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'receiver', 'content', 'timestamp', 'reply_to', 'view_replies')
    list_filter = ('sender', 'receiver', 'timestamp')
    search_fields = ('content', 'sender__username', 'receiver__username')

    @admin.display(description='Replies to this message')
    def view_replies(self, obj):
        replies = obj.replies.all()
        if replies.exists():
            return '\n'.join(f'Reply from {r.sender.username}: {r.content}' for r in replies)
        return 'No replies'


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ('level', 'stream')


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('name', 'classroom', 'parent')
    list_filter = ('classroom',)
    search_fields = ('name', 'parent__username')


admin.site.register(ProgressUpdate)
admin.site.register(Meeting)