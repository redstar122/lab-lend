from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def custodian_required(view_func):
    """
    Only the laboratory custodian may use LabLend.

    The custodian is any account with "Staff status" turned on
    (superusers made with `createsuperuser` are staff automatically).
    - Not logged in      -> sent to the login page (by @login_required)
    - Logged in, not staff -> "Access Denied" page (HTTP 403, templates/403.html)
    """
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapper
