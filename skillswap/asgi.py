"""
ASGI config for SkillSwap project.
"""
import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack

# Set Django settings module FIRST
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'skillswap.settings')

# Initialize Django BEFORE importing any modules that use models
django_asgi_app = get_asgi_application()

# Now import routing (after Django apps are loaded)
from chat.routing import websocket_urlpatterns

application = ProtocolTypeRouter({
    'http': django_asgi_app,
    'websocket': AuthMiddlewareStack(
        URLRouter(
            websocket_urlpatterns
        )
    ),
})