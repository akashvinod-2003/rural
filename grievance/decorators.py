from django.contrib.auth.decorators import login_required
from django.shortcuts import render


def has_role(user, roles):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    if isinstance(roles, str):
        roles = [roles]
    return user.groups.filter(name__in=roles).exists()


def get_user_role(user):
    if not user.is_authenticated:
        return 'guest'
    if user.is_superuser or user.groups.filter(name='officer').exists():
        return 'officer'
    if user.groups.filter(name='worker').exists():
        return 'worker'
    if user.groups.filter(name='citizen').exists():
        return 'citizen'
    return 'guest'


def role_required(roles):
    def decorator(view_func):
        @login_required
        def wrapped(request, *args, **kwargs):
            if has_role(request.user, roles):
                return view_func(request, *args, **kwargs)
            return render(request, 'grievance/access_denied.html', status=403)

        return wrapped

    return decorator
