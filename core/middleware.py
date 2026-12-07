from django.http import Http404
from django.urls import reverse


class HideDjangoAdminMiddleware:
    """Django's built-in admin site (/admin/) is only for superusers. Everyone else,
    gets the normal "404 Not found" page"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith(reverse("admin:index")) and not request.user.is_superuser:
            raise Http404
        return self.get_response(request)