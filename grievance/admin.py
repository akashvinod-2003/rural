from django.contrib import admin

from .models import Complaint, WorkerProfile


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = (
        'complaint_id',
        'title',
        'category',
        'priority',
        'status',
        'location',
        'assigned_worker',
        'created_at',
    )
    list_filter = ('category', 'priority', 'status')
    search_fields = ('complaint_id', 'title', 'location')


@admin.register(WorkerProfile)
class WorkerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'category')
    list_filter = ('category',)
    search_fields = ('user__username',)
