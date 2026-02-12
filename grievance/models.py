import random
import string

from django.conf import settings
from django.db import models
from django.utils import timezone


CATEGORY_CHOICES = [
    ('ROAD', 'Road and Transport'),
    ('WATER', 'Water Supply'),
    ('ELECTRICITY', 'Electricity'),
    ('SANITATION', 'Sanitation'),
    ('HEALTH', 'Health Services'),
    ('OTHER', 'Other'),
]

PRIORITY_CHOICES = [
    ('HIGH', 'High'),
    ('NORMAL', 'Normal'),
]

STATUS_CHOICES = [
    ('NEW', 'New'),
    ('IN_PROGRESS', 'In Progress'),
    ('COMPLETED', 'Completed (Pending Approval)'),
    ('RESOLVED', 'Resolved'),
    ('DUPLICATE', 'Duplicate'),
]

WORKER_STATUS_CHOICES = [
    ('PENDING', 'Pending Approval'),
    ('APPROVED', 'Approved'),
    ('REJECTED', 'Rejected'),
]


class Complaint(models.Model):
    complaint_id = models.CharField(max_length=12, unique=True, editable=False)
    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='complaints',
        on_delete=models.CASCADE,
    )
    title = models.CharField(max_length=120)
    description = models.TextField()
    location = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='NEW')
    assigned_worker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='assigned_complaints',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    duplicate_of = models.ForeignKey(
        'self',
        related_name='duplicates',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    feedback_rating = models.PositiveSmallIntegerField(null=True, blank=True)
    feedback_comment = models.CharField(max_length=250, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.complaint_id} - {self.title}'

    def save(self, *args, **kwargs):
        if not self.complaint_id:
            self.complaint_id = self._generate_unique_id()
        super().save(*args, **kwargs)

    def _generate_unique_id(self):
        while True:
            code = 'GRV' + ''.join(random.choices(string.digits, k=6))
            if not Complaint.objects.filter(complaint_id=code).exists():
                return code


class WorkerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        related_name='worker_profile',
        on_delete=models.CASCADE,
    )
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        blank=True,
        help_text='Leave blank to allow general assignments.',
    )
    status = models.CharField(
        max_length=20,
        choices=WORKER_STATUS_CHOICES,
        default='PENDING',
        help_text='Approval status by officer.',
    )
    applied_at = models.DateTimeField(default=timezone.now)
    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)

    def __str__(self):
        if self.category:
            return f'{self.user.username} - {self.get_category_display()} ({self.get_status_display()})'
        return f'{self.user.username} - General ({self.get_status_display()})'
