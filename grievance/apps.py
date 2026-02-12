from django.apps import AppConfig


class GrievanceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'grievance'

    def ready(self):
        from django.db.models.signals import post_migrate
        from .signals import create_roles

        post_migrate.connect(create_roles, sender=self)
