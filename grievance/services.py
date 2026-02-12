from django.contrib.auth.models import User
from django.db.models import Count, Q

from .models import Complaint


CATEGORY_KEYWORDS = {
    'ROAD': ['road', 'pothole', 'street', 'bridge', 'traffic'],
    'WATER': ['water', 'tap', 'pipe', 'pipeline', 'leak', 'drain'],
    'ELECTRICITY': ['electric', 'electricity', 'power', 'wire', 'pole', 'transformer'],
    'SANITATION': ['garbage', 'waste', 'sewage', 'toilet', 'clean', 'drainage'],
    'HEALTH': ['clinic', 'hospital', 'medicine', 'ambulance', 'fever', 'disease'],
}

SEVERITY_KEYWORDS = [
    'urgent',
    'danger',
    'accident',
    'fire',
    'collapsed',
    'flood',
    'contaminated',
    'outage',
]

ESSENTIAL_CATEGORIES = {'WATER', 'ELECTRICITY', 'HEALTH'}


def normalize_text(text):
    return ' '.join(text.lower().split())


def detect_category(text):
    normalized = normalize_text(text)
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in normalized for keyword in keywords):
            return category
    return 'OTHER'


def detect_priority(category, text):
    normalized = normalize_text(text)
    if category in ESSENTIAL_CATEGORIES:
        return 'HIGH'
    if any(keyword in normalized for keyword in SEVERITY_KEYWORDS):
        return 'HIGH'
    return 'NORMAL'


def find_duplicate(category, location, title):
    return (
        Complaint.objects.filter(
            category=category,
            location__iexact=location,
            title__iexact=title,
        )
        .exclude(status='DUPLICATE')
        .order_by('-created_at')
        .first()
    )


def auto_assign_worker(complaint):
    base_workers = User.objects.filter(groups__name='worker', worker_profile__status='APPROVED')

    def pick_worker(queryset):
        return (
            queryset.annotate(
                open_count=Count(
                    'assigned_complaints',
                    filter=Q(assigned_complaints__status__in=['NEW', 'IN_PROGRESS']),
                )
            )
            .order_by('open_count', 'username')
            .first()
        )

    worker = pick_worker(base_workers.filter(worker_profile__category=complaint.category))
    if not worker:
        worker = pick_worker(
            base_workers.filter(
                Q(worker_profile__category__isnull=True)
                | Q(worker_profile__category='')
            )
        )
    if worker:
        complaint.assigned_worker = worker
        complaint.save(update_fields=['assigned_worker'])
        return worker
    return None
