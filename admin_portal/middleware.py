# -*- coding: utf-8 -*-
"""
Admin Portal - Middleware
=========================
"""
import json
from pathlib import Path
from django.shortcuts import render
from django.conf import settings


class MaintenanceModeMiddleware:
    """Check for maintenance mode and show maintenance page."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.config_path = Path(settings.BASE_DIR) / 'config.json'

    def __call__(self, request):
        # Check maintenance mode
        if self._is_maintenance_mode():
            # Allow health check endpoint
            if request.path == '/health/':
                return self.get_response(request)
            # Return maintenance page
            return render(request, 'admin_portal/maintenance.html', status=503)

        return self.get_response(request)

    def _is_maintenance_mode(self):
        """Check if maintenance mode is enabled."""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r') as f:
                    config = json.load(f)
                    return config.get('maintenance_mode', 0) == 1
        except (json.JSONDecodeError, IOError):
            pass
        return False

