from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.utils import timezone

from grievance.models import WorkerProfile


SAMPLE_WORKERS = [
    ('road_worker', 'ROAD', 'Road', 'Worker'),
    ('water_worker', 'WATER', 'Water', 'Worker'),
    ('electric_worker', 'ELECTRICITY', 'Electric', 'Worker'),
    ('sanitation_worker', 'SANITATION', 'Sanitation', 'Worker'),
    ('health_worker', 'HEALTH', 'Health', 'Worker'),
]


class Command(BaseCommand):
    help = 'Create 5 approved sample workers for the core categories.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--password',
            default='Worker@123',
            help='Password to set for all sample workers (default: Worker@123).',
        )
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Delete existing sample workers before recreating them.',
        )

    def handle(self, *args, **options):
        password = options['password']
        reset = options['reset']

        worker_group, _ = Group.objects.get_or_create(name='worker')

        if reset:
            usernames = [username for username, *_ in SAMPLE_WORKERS]
            User.objects.filter(username__in=usernames).delete()

        created = 0
        updated = 0
        for username, category, first_name, last_name in SAMPLE_WORKERS:
            user, was_created = User.objects.get_or_create(
                username=username,
                defaults={
                    'first_name': first_name,
                    'last_name': last_name,
                    'email': f'{username}@example.com',
                },
            )
            if was_created:
                user.set_password(password)
                user.save()
                created += 1
            else:
                updated += 1

            user.groups.add(worker_group)

            profile, _ = WorkerProfile.objects.get_or_create(user=user)
            profile.category = category
            profile.status = 'APPROVED'
            profile.approved_at = timezone.now()
            profile.rejection_reason = ''
            profile.save()

        self.stdout.write(
            self.style.SUCCESS(
                f'Sample workers ready. Created: {created}, Updated: {updated}.'
            )
        )
