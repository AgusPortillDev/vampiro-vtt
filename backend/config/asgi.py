import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django_app = get_asgi_application()

from channels.auth import AuthMiddlewareStack  # noqa: E402
from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402
from channels.security.websocket import OriginValidator  # noqa: E402
from django.conf import settings  # noqa: E402
from django.urls import path  # noqa: E402

from juego.sala import SalaConsumer  # noqa: E402

origenes = [*settings.ALLOWED_HOSTS, *settings.CSRF_TRUSTED_ORIGINS]
application = ProtocolTypeRouter({
    "http": django_app,
    "websocket": OriginValidator(
        AuthMiddlewareStack(URLRouter([path("ws/partidas/<uuid:pid>", SalaConsumer.as_asgi())])), origenes),
})
