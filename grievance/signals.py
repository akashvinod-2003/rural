from django.contrib.auth.models import Group, User
from django.db.models.signals import m2m_changed

from .models import WorkerProfile


ROLE_GROUPS = ['citizen', 'officer', 'worker']


def create_roles(sender, **kwargs):
    for role in ROLE_GROUPS:
        Group.objects.get_or_create(name=role)


def ensure_worker_profile(sender, instance, action, pk_set, **kwargs):
    if action != 'post_add':
        return
    worker_group = Group.objects.filter(name='worker').first()
    if not worker_group or worker_group.pk not in pk_set:
        return
    WorkerProfile.objects.get_or_create(user=instance)


m2m_changed.connect(ensure_worker_profile, sender=User.groups.through)
