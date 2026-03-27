# -*- coding: utf-8 -*-
"""
Admin Service - URL Configuration
=================================
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Django Admin (internal)
    path('django-admin/', admin.site.urls),

    # Admin Portal
    path('', include('admin_portal.urls')),
]

# Serve static and media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

