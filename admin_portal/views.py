# -*- coding: utf-8 -*-
"""
Admin Portal - Views
====================
Controls all subsystems:
- Accounts (User Management)
- Profiles (Talent Management)
- Organizations
- Applications
- Media
- Intelligence
- Matching
- Communications
- Analytics
- Security
- Storage
- Administration
- DevOps
- Website
"""
import json
import logging
import requests
from functools import wraps

from django.conf import settings
from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods, require_GET, require_POST
from django.views.decorators.csrf import csrf_protect
from django.contrib import messages
from django.utils import timezone
from django.core.paginator import Paginator
from django.db.models import Count, Q

from .models import AdminUser, AdminLoginHistory, AdminAuditLog, SystemSetting, Announcement

logger = logging.getLogger('admin_portal')


# ═══════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def get_client_ip(request):
    """Get client IP address."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '0.0.0.0')


def log_audit(user, action, resource_type, resource_id='', description='', request=None, old_values=None, new_values=None):
    """Create an audit log entry."""
    try:
        AdminAuditLog.objects.create(
            user=user,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id),
            description=description,
            ip_address=get_client_ip(request) if request else None,
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500] if request else '',
            old_values=old_values,
            new_values=new_values,
        )
    except Exception as e:
        logger.error(f"Failed to create audit log: {e}")


def api_request(method, endpoint, params=None, data=None, timeout=10):
    """Make a request to the API service."""
    url = f"{settings.API_SERVICE_URL}{endpoint}"
    try:
        if method.upper() == 'GET':
            response = requests.get(url, params=params, timeout=timeout)
        elif method.upper() == 'POST':
            response = requests.post(url, json=data, timeout=timeout)
        elif method.upper() == 'PUT':
            response = requests.put(url, json=data, timeout=timeout)
        elif method.upper() == 'PATCH':
            response = requests.patch(url, json=data, timeout=timeout)
        elif method.upper() == 'DELETE':
            response = requests.delete(url, timeout=timeout)
        else:
            return None, "Invalid method"

        return response, None
    except requests.exceptions.Timeout:
        return None, "Request timed out"
    except requests.exceptions.ConnectionError:
        return None, "Failed to connect to API service"
    except Exception as e:
        logger.error(f"API request failed: {e}")
        return None, str(e)


def admin_required(view_func):
    """Decorator to require admin authentication."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('admin_portal:login')
        if not isinstance(request.user, AdminUser):
            return redirect('admin_portal:login')
        return view_func(request, *args, **kwargs)
    return wrapper


def role_required(*roles):
    """Decorator to require specific roles."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('admin_portal:login')
            if request.user.role not in roles and request.user.role != 'super_admin':
                messages.error(request, 'You do not have permission to access this page.')
                return redirect('admin_portal:dashboard')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


# ═══════════════════════════════════════════════════════════════
# AUTHENTICATION VIEWS
# ═══════════════════════════════════════════════════════════════

@require_http_methods(["GET", "POST"])
def login_view(request):
    """Admin login page."""
    if request.user.is_authenticated:
        return redirect('admin_portal:dashboard')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')
        remember = request.POST.get('remember', False)

        try:
            user = AdminUser.objects.get(email=email)

            if not user.is_active:
                AdminLoginHistory.objects.create(
                    user=user,
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                    success=False,
                    failure_reason='Account disabled'
                )
                messages.error(request, 'Your account has been disabled.')
                return render(request, 'admin_portal/login.html')

            if user.check_password(password):
                login(request, user)
                user.last_login_ip = get_client_ip(request)
                user.last_activity = timezone.now()
                user.save(update_fields=['last_login_ip', 'last_activity'])

                AdminLoginHistory.objects.create(
                    user=user,
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                    success=True
                )
                log_audit(user, 'login', 'auth', description='Admin login', request=request)

                if not remember:
                    request.session.set_expiry(0)

                next_url = request.GET.get('next', 'admin_portal:dashboard')
                return redirect(next_url)
            else:
                AdminLoginHistory.objects.create(
                    user=user,
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                    success=False,
                    failure_reason='Invalid password'
                )
                messages.error(request, 'Invalid email or password.')
        except AdminUser.DoesNotExist:
            messages.error(request, 'Invalid email or password.')

    return render(request, 'admin_portal/login.html')


@login_required
def logout_view(request):
    """Admin logout."""
    if request.user.is_authenticated:
        log_audit(request.user, 'logout', 'auth', description='Admin logout', request=request)
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('admin_portal:login')


# ═══════════════════════════════════════════════════════════════
# DASHBOARD
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def dashboard(request):
    """Main admin dashboard with overview of all subsystems."""
    stats = get_platform_stats()
    recent_activities = AdminAuditLog.objects.select_related('user')[:10]

    now = timezone.now()
    announcements = Announcement.objects.filter(
        is_active=True,
        starts_at__lte=now
    ).filter(
        Q(ends_at__isnull=True) | Q(ends_at__gte=now)
    ).filter(
        Q(target='all') | Q(target='admin')
    )[:5]

    # Get subsystem health status
    subsystem_status = get_subsystem_status()

    context = {
        'stats': stats,
        'recent_activities': recent_activities,
        'announcements': announcements,
        'subsystem_status': subsystem_status,
    }
    return render(request, 'admin_portal/dashboard.html', context)


def get_platform_stats():
    """Get platform statistics from API service."""
    response, error = api_request('GET', '/api/v1/analytics/stats/', timeout=5)
    if response and response.status_code == 200:
        return response.json().get('data', {})

    return {
        'total_users': 0,
        'total_talents': 0,
        'total_organizations': 0,
        'total_opportunities': 0,
        'total_applications': 0,
        'active_users_today': 0,
        'new_users_week': 0,
        'pending_verifications': 0,
    }


def get_subsystem_status():
    """Check health of all subsystems."""
    subsystems = {
        'api_service': {'name': 'API Service', 'url': settings.API_SERVICE_URL},
        'website': {'name': 'Website', 'url': settings.MAIN_WEBSITE_URL},
        'talent_portal': {'name': 'Talent Portal', 'url': settings.TALENT_PORTAL_URL},
    }

    status = {}
    for key, info in subsystems.items():
        try:
            response = requests.get(f"{info['url']}/health/", timeout=3)
            status[key] = {
                'name': info['name'],
                'healthy': response.status_code == 200,
                'status_code': response.status_code,
            }
        except:
            status[key] = {
                'name': info['name'],
                'healthy': False,
                'status_code': 0,
            }

    return status


# ═══════════════════════════════════════════════════════════════
# USER MANAGEMENT (accounts subsystem)
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
@role_required('super_admin', 'admin')
def users_list(request):
    """List all platform users."""
    page = request.GET.get('page', 1)
    search = request.GET.get('search', '')
    role_filter = request.GET.get('role', '')
    status_filter = request.GET.get('status', '')

    params = {'page': page}
    if search:
        params['search'] = search
    if role_filter:
        params['role'] = role_filter
    if status_filter:
        params['status'] = status_filter

    response, error = api_request('GET', '/api/v1/users/', params=params)

    if response and response.status_code == 200:
        data = response.json()
        users = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        users = []
        total_count = 0
        if error:
            messages.error(request, error)

    context = {
        'users': users,
        'total_count': total_count,
        'search': search,
        'role_filter': role_filter,
        'status_filter': status_filter,
        'page': page,
    }
    return render(request, 'admin_portal/users/list.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin')
def user_detail(request, user_id):
    """View user details."""
    response, error = api_request('GET', f'/api/v1/users/{user_id}/')

    if response and response.status_code == 200:
        user_data = response.json().get('data', {})
    else:
        messages.error(request, error or 'User not found.')
        return redirect('admin_portal:users_list')

    context = {'user_data': user_data}
    return render(request, 'admin_portal/users/detail.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin')
@require_http_methods(["GET", "POST"])
def user_edit(request, user_id):
    """Edit user details."""
    if request.method == 'POST':
        data = {
            'first_name': request.POST.get('first_name'),
            'last_name': request.POST.get('last_name'),
            'is_active': request.POST.get('is_active') == 'on',
        }
        response, error = api_request('PATCH', f'/api/v1/users/{user_id}/', data=data)

        if response and response.status_code == 200:
            log_audit(request.user, 'update', 'user', user_id, f"Updated user", request=request)
            messages.success(request, 'User updated successfully.')
            return redirect('admin_portal:user_detail', user_id=user_id)
        else:
            messages.error(request, error or 'Failed to update user.')

    response, error = api_request('GET', f'/api/v1/users/{user_id}/')
    if response and response.status_code == 200:
        user_data = response.json().get('data', {})
    else:
        messages.error(request, 'User not found.')
        return redirect('admin_portal:users_list')

    context = {'user_data': user_data}
    return render(request, 'admin_portal/users/edit.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin')
@require_POST
def user_toggle_status(request, user_id):
    """Toggle user active status."""
    response, error = api_request('POST', f'/api/v1/users/{user_id}/toggle-status/')

    if response and response.status_code == 200:
        log_audit(request.user, 'update', 'user', user_id, 'Toggled user status', request=request)
        messages.success(request, 'User status updated.')
    else:
        messages.error(request, error or 'Failed to update status.')

    return redirect('admin_portal:user_detail', user_id=user_id)


@login_required
@admin_required
@role_required('super_admin')
@require_POST
def user_reset_password(request, user_id):
    """Send password reset email to user."""
    response, error = api_request('POST', f'/api/v1/users/{user_id}/reset-password/')

    if response and response.status_code == 200:
        log_audit(request.user, 'other', 'user', user_id, 'Sent password reset', request=request)
        messages.success(request, 'Password reset email sent.')
    else:
        messages.error(request, error or 'Failed to send reset email.')

    return redirect('admin_portal:user_detail', user_id=user_id)


# ═══════════════════════════════════════════════════════════════
# TALENT PROFILES (profiles subsystem)
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def talents_list(request):
    """List all talent profiles."""
    page = request.GET.get('page', 1)
    search = request.GET.get('search', '')
    verified = request.GET.get('verified', '')

    params = {'page': page}
    if search:
        params['search'] = search
    if verified:
        params['verified'] = verified

    response, error = api_request('GET', '/api/v1/profiles/', params=params)

    if response and response.status_code == 200:
        data = response.json()
        talents = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        talents = []
        total_count = 0

    context = {
        'talents': talents,
        'total_count': total_count,
        'search': search,
        'verified': verified,
        'page': page,
    }
    return render(request, 'admin_portal/talents/list.html', context)


@login_required
@admin_required
def talent_detail(request, profile_id):
    """View talent profile details."""
    response, error = api_request('GET', f'/api/v1/profiles/{profile_id}/')

    if response and response.status_code == 200:
        profile_data = response.json().get('data', {})
    else:
        messages.error(request, 'Profile not found.')
        return redirect('admin_portal:talents_list')

    context = {'profile': profile_data}
    return render(request, 'admin_portal/talents/detail.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin')
@require_POST
def talent_verify(request, profile_id):
    """Verify a talent profile."""
    response, error = api_request('POST', f'/api/v1/profiles/{profile_id}/verify/')

    if response and response.status_code == 200:
        log_audit(request.user, 'approve', 'profile', profile_id, 'Verified profile', request=request)
        messages.success(request, 'Profile verified successfully.')
    else:
        messages.error(request, error or 'Failed to verify profile.')

    return redirect('admin_portal:talent_detail', profile_id=profile_id)


# ═══════════════════════════════════════════════════════════════
# ORGANIZATIONS (organizations subsystem)
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def organizations_list(request):
    """List all organizations."""
    page = request.GET.get('page', 1)
    search = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')

    params = {'page': page}
    if search:
        params['search'] = search
    if status_filter:
        params['status'] = status_filter

    response, error = api_request('GET', '/api/v1/organizations/', params=params)

    if response and response.status_code == 200:
        data = response.json()
        organizations = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        organizations = []
        total_count = 0

    context = {
        'organizations': organizations,
        'total_count': total_count,
        'search': search,
        'status_filter': status_filter,
        'page': page,
    }
    return render(request, 'admin_portal/organizations/list.html', context)


@login_required
@admin_required
def organization_detail(request, org_id):
    """View organization details."""
    response, error = api_request('GET', f'/api/v1/organizations/{org_id}/')

    if response and response.status_code == 200:
        org_data = response.json().get('data', {})
    else:
        messages.error(request, 'Organization not found.')
        return redirect('admin_portal:organizations_list')

    context = {'organization': org_data}
    return render(request, 'admin_portal/organizations/detail.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin')
@require_POST
def organization_verify(request, org_id):
    """Verify an organization."""
    response, error = api_request('POST', f'/api/v1/organizations/{org_id}/verify/')

    if response and response.status_code == 200:
        log_audit(request.user, 'approve', 'organization', org_id, 'Verified organization', request=request)
        messages.success(request, 'Organization verified successfully.')
    else:
        messages.error(request, error or 'Failed to verify organization.')

    return redirect('admin_portal:organization_detail', org_id=org_id)


@login_required
@admin_required
@role_required('super_admin', 'admin')
@require_POST
def organization_toggle_status(request, org_id):
    """Toggle organization status."""
    response, error = api_request('POST', f'/api/v1/organizations/{org_id}/toggle-status/')

    if response and response.status_code == 200:
        log_audit(request.user, 'update', 'organization', org_id, 'Toggled status', request=request)
        messages.success(request, 'Organization status updated.')
    else:
        messages.error(request, error or 'Failed to update status.')

    return redirect('admin_portal:organization_detail', org_id=org_id)


# ═══════════════════════════════════════════════════════════════
# OPPORTUNITIES (organizations subsystem)
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def opportunities_list(request):
    """List all opportunities."""
    page = request.GET.get('page', 1)
    search = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    type_filter = request.GET.get('type', '')

    params = {'page': page}
    if search:
        params['search'] = search
    if status_filter:
        params['status'] = status_filter
    if type_filter:
        params['type'] = type_filter

    response, error = api_request('GET', '/api/v1/organizations/opportunities/', params=params)

    if response and response.status_code == 200:
        data = response.json()
        opportunities = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        opportunities = []
        total_count = 0

    context = {
        'opportunities': opportunities,
        'total_count': total_count,
        'search': search,
        'status_filter': status_filter,
        'type_filter': type_filter,
        'page': page,
    }
    return render(request, 'admin_portal/opportunities/list.html', context)


@login_required
@admin_required
def opportunity_detail(request, opp_id):
    """View opportunity details."""
    response, error = api_request('GET', f'/api/v1/organizations/opportunities/{opp_id}/')

    if response and response.status_code == 200:
        opp_data = response.json().get('data', {})
    else:
        messages.error(request, 'Opportunity not found.')
        return redirect('admin_portal:opportunities_list')

    context = {'opportunity': opp_data}
    return render(request, 'admin_portal/opportunities/detail.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin')
@require_POST
def opportunity_toggle_status(request, opp_id):
    """Toggle opportunity status."""
    response, error = api_request('POST', f'/api/v1/organizations/opportunities/{opp_id}/toggle-status/')

    if response and response.status_code == 200:
        log_audit(request.user, 'update', 'opportunity', opp_id, 'Toggled status', request=request)
        messages.success(request, 'Opportunity status updated.')
    else:
        messages.error(request, error or 'Failed to update status.')

    return redirect('admin_portal:opportunity_detail', opp_id=opp_id)


# ═══════════════════════════════════════════════════════════════
# APPLICATIONS (applications subsystem)
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def applications_list(request):
    """List all applications."""
    page = request.GET.get('page', 1)
    status_filter = request.GET.get('status', '')

    params = {'page': page}
    if status_filter:
        params['status'] = status_filter

    response, error = api_request('GET', '/api/v1/applications/', params=params)

    if response and response.status_code == 200:
        data = response.json()
        applications = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        applications = []
        total_count = 0

    context = {
        'applications': applications,
        'total_count': total_count,
        'status_filter': status_filter,
        'page': page,
    }
    return render(request, 'admin_portal/applications/list.html', context)


@login_required
@admin_required
def application_detail(request, app_id):
    """View application details."""
    response, error = api_request('GET', f'/api/v1/applications/{app_id}/')

    if response and response.status_code == 200:
        app_data = response.json().get('data', {})
    else:
        messages.error(request, 'Application not found.')
        return redirect('admin_portal:applications_list')

    context = {'application': app_data}
    return render(request, 'admin_portal/applications/detail.html', context)


# ═══════════════════════════════════════════════════════════════
# MEDIA (media subsystem)
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def media_list(request):
    """List all media files."""
    page = request.GET.get('page', 1)
    type_filter = request.GET.get('type', '')

    params = {'page': page}
    if type_filter:
        params['type'] = type_filter

    response, error = api_request('GET', '/api/v1/media/', params=params)

    if response and response.status_code == 200:
        data = response.json()
        media_files = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        media_files = []
        total_count = 0

    context = {
        'media_files': media_files,
        'total_count': total_count,
        'type_filter': type_filter,
        'page': page,
    }
    return render(request, 'admin_portal/media/list.html', context)


@login_required
@admin_required
def media_detail(request, media_id):
    """View media file details."""
    response, error = api_request('GET', f'/api/v1/media/{media_id}/')

    if response and response.status_code == 200:
        media_data = response.json().get('data', {})
    else:
        messages.error(request, 'Media not found.')
        return redirect('admin_portal:media_list')

    context = {'media': media_data}
    return render(request, 'admin_portal/media/detail.html', context)


@login_required
@admin_required
def documents_list(request):
    """List all documents."""
    page = request.GET.get('page', 1)

    response, error = api_request('GET', '/api/v1/media/documents/', params={'page': page})

    if response and response.status_code == 200:
        data = response.json()
        documents = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        documents = []
        total_count = 0

    context = {
        'documents': documents,
        'total_count': total_count,
        'page': page,
    }
    return render(request, 'admin_portal/media/documents.html', context)


# ═══════════════════════════════════════════════════════════════
# INTELLIGENCE (intelligence subsystem)
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def intelligence_dashboard(request):
    """Intelligence subsystem dashboard."""
    response, error = api_request('GET', '/api/v1/intelligence/stats/')

    if response and response.status_code == 200:
        stats = response.json().get('data', {})
    else:
        stats = {}

    context = {'stats': stats}
    return render(request, 'admin_portal/intelligence/dashboard.html', context)


@login_required
@admin_required
def skills_taxonomy(request):
    """Manage skills taxonomy."""
    response, error = api_request('GET', '/api/v1/intelligence/skills/')

    if response and response.status_code == 200:
        skills = response.json().get('results', [])
    else:
        skills = []

    context = {'skills': skills}
    return render(request, 'admin_portal/intelligence/skills.html', context)


@login_required
@admin_required
def cv_parsing_logs(request):
    """View CV parsing logs."""
    page = request.GET.get('page', 1)

    response, error = api_request('GET', '/api/v1/intelligence/cv-parsing/', params={'page': page})

    if response and response.status_code == 200:
        data = response.json()
        logs = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        logs = []
        total_count = 0

    context = {
        'logs': logs,
        'total_count': total_count,
        'page': page,
    }
    return render(request, 'admin_portal/intelligence/cv_parsing.html', context)


# ═══════════════════════════════════════════════════════════════
# MATCHING (matching subsystem)
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def matching_dashboard(request):
    """Matching subsystem dashboard."""
    response, error = api_request('GET', '/api/v1/matching/stats/')

    if response and response.status_code == 200:
        stats = response.json().get('data', {})
    else:
        stats = {}

    context = {'stats': stats}
    return render(request, 'admin_portal/matching/dashboard.html', context)


@login_required
@admin_required
def match_scores(request):
    """View match scores."""
    page = request.GET.get('page', 1)

    response, error = api_request('GET', '/api/v1/matching/scores/', params={'page': page})

    if response and response.status_code == 200:
        data = response.json()
        scores = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        scores = []
        total_count = 0

    context = {
        'scores': scores,
        'total_count': total_count,
        'page': page,
    }
    return render(request, 'admin_portal/matching/scores.html', context)


@login_required
@admin_required
def recommendations_list(request):
    """View recommendations."""
    page = request.GET.get('page', 1)

    response, error = api_request('GET', '/api/v1/matching/recommendations/', params={'page': page})

    if response and response.status_code == 200:
        data = response.json()
        recommendations = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        recommendations = []
        total_count = 0

    context = {
        'recommendations': recommendations,
        'total_count': total_count,
        'page': page,
    }
    return render(request, 'admin_portal/matching/recommendations.html', context)


# ═══════════════════════════════════════════════════════════════
# COMMUNICATIONS (communications subsystem)
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def communications_dashboard(request):
    """Communications subsystem dashboard."""
    response, error = api_request('GET', '/api/v1/communications/stats/')

    if response and response.status_code == 200:
        stats = response.json().get('data', {})
    else:
        stats = {}

    context = {'stats': stats}
    return render(request, 'admin_portal/communications/dashboard.html', context)


@login_required
@admin_required
def notifications_list(request):
    """View all notifications."""
    page = request.GET.get('page', 1)

    response, error = api_request('GET', '/api/v1/communications/notifications/', params={'page': page})

    if response and response.status_code == 200:
        data = response.json()
        notifications = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        notifications = []
        total_count = 0

    context = {
        'notifications': notifications,
        'total_count': total_count,
        'page': page,
    }
    return render(request, 'admin_portal/communications/notifications.html', context)


@login_required
@admin_required
def email_logs(request):
    """View email logs."""
    page = request.GET.get('page', 1)

    response, error = api_request('GET', '/api/v1/communications/emails/', params={'page': page})

    if response and response.status_code == 200:
        data = response.json()
        emails = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        emails = []
        total_count = 0

    context = {
        'emails': emails,
        'total_count': total_count,
        'page': page,
    }
    return render(request, 'admin_portal/communications/emails.html', context)


@login_required
@admin_required
def messages_list(request):
    """View all messages."""
    page = request.GET.get('page', 1)

    response, error = api_request('GET', '/api/v1/communications/messages/', params={'page': page})

    if response and response.status_code == 200:
        data = response.json()
        msg_list = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        msg_list = []
        total_count = 0

    context = {
        'messages': msg_list,
        'total_count': total_count,
        'page': page,
    }
    return render(request, 'admin_portal/communications/messages.html', context)


@login_required
@admin_required
def push_notifications(request):
    """Manage push notifications."""
    page = request.GET.get('page', 1)
    notification_type = request.GET.get('type', '')
    audience = request.GET.get('audience', '')

    params = {'page': page}
    if notification_type:
        params['type'] = notification_type
    if audience:
        params['audience'] = audience

    response, error = api_request('GET', '/api/v1/communications/push/', params=params)

    if response and response.status_code == 200:
        data = response.json()
        notifications = data.get('results', [])
        stats = data.get('stats', {})
    else:
        notifications = []
        stats = {}

    context = {
        'notifications': notifications,
        'stats': stats,
        'page': page,
    }
    return render(request, 'admin_portal/communications/push_notifications.html', context)


@login_required
@admin_required
def newsletters(request):
    """Manage newsletters and subscribers."""
    active_tab = request.GET.get('tab', 'newsletters')
    page = request.GET.get('page', 1)

    # Get stats
    stats_response, _ = api_request('GET', '/api/v1/communications/newsletters/stats/')
    stats = stats_response.json().get('data', {}) if stats_response and stats_response.status_code == 200 else {}

    # Get newsletters
    newsletters_response, _ = api_request('GET', '/api/v1/communications/newsletters/', params={'page': page})
    newsletters_data = newsletters_response.json() if newsletters_response and newsletters_response.status_code == 200 else {}

    # Get subscribers
    subscribers_response, _ = api_request('GET', '/api/v1/communications/newsletters/subscribers/', params={'page': page})
    subscribers_data = subscribers_response.json() if subscribers_response and subscribers_response.status_code == 200 else {}

    # Get segments
    segments_response, _ = api_request('GET', '/api/v1/communications/newsletters/segments/')
    segments_data = segments_response.json() if segments_response and segments_response.status_code == 200 else {}

    context = {
        'active_tab': active_tab,
        'stats': stats,
        'newsletters': newsletters_data.get('results', []),
        'subscribers': subscribers_data.get('results', []),
        'segments': segments_data.get('results', []),
        'page': page,
    }
    return render(request, 'admin_portal/communications/newsletters.html', context)


@login_required
@admin_required
def blast_emails(request):
    """Manage blast email campaigns with CSV/Excel file upload support."""
    import csv
    import io

    page = request.GET.get('page', 1)
    status = request.GET.get('status', '')
    campaign_type = request.GET.get('type', '')

    # Handle file upload for recipient parsing
    parsed_recipients = []
    upload_error = None

    if request.method == 'POST' and request.FILES.get('recipients_file'):
        uploaded_file = request.FILES['recipients_file']
        file_name = uploaded_file.name.lower()

        try:
            if file_name.endswith('.csv'):
                # Parse CSV file
                decoded_file = uploaded_file.read().decode('utf-8')
                reader = csv.DictReader(io.StringIO(decoded_file))

                for row in reader:
                    # Try different common column names for email and name
                    email = (row.get('email') or row.get('Email') or row.get('EMAIL') or
                             row.get('e-mail') or row.get('E-mail') or row.get('email_address') or
                             row.get('Email Address') or '').strip()

                    name = (row.get('name') or row.get('Name') or row.get('NAME') or
                            row.get('full_name') or row.get('Full Name') or row.get('fullname') or '').strip()

                    # If no name column, try first_name + last_name
                    if not name:
                        first = (row.get('first_name') or row.get('First Name') or
                                 row.get('firstname') or row.get('FirstName') or '').strip()
                        last = (row.get('last_name') or row.get('Last Name') or
                                row.get('lastname') or row.get('LastName') or '').strip()
                        name = f"{first} {last}".strip()

                    if email and '@' in email:
                        parsed_recipients.append({
                            'email': email,
                            'name': name or email.split('@')[0],
                        })

            elif file_name.endswith(('.xlsx', '.xls')):
                # Parse Excel file
                try:
                    import openpyxl

                    workbook = openpyxl.load_workbook(uploaded_file, read_only=True, data_only=True)
                    sheet = workbook.active

                    # Get header row
                    headers = []
                    for cell in sheet[1]:
                        headers.append(str(cell.value or '').lower().strip())

                    # Find email and name column indices
                    email_idx = None
                    name_idx = None
                    first_name_idx = None
                    last_name_idx = None

                    for i, h in enumerate(headers):
                        if h in ['email', 'e-mail', 'email address', 'email_address']:
                            email_idx = i
                        elif h in ['name', 'full name', 'fullname', 'full_name']:
                            name_idx = i
                        elif h in ['first name', 'firstname', 'first_name']:
                            first_name_idx = i
                        elif h in ['last name', 'lastname', 'last_name']:
                            last_name_idx = i

                    if email_idx is None:
                        upload_error = "Could not find email column in Excel file. Please ensure you have a column named 'Email'."
                    else:
                        # Parse data rows
                        for row_idx, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
                            if row_idx > 10001:  # Limit to 10,000 recipients
                                break

                            email = str(row[email_idx] or '').strip() if email_idx < len(row) else ''

                            if name_idx is not None and name_idx < len(row):
                                name = str(row[name_idx] or '').strip()
                            elif first_name_idx is not None or last_name_idx is not None:
                                first = str(row[first_name_idx] or '').strip() if first_name_idx is not None and first_name_idx < len(row) else ''
                                last = str(row[last_name_idx] or '').strip() if last_name_idx is not None and last_name_idx < len(row) else ''
                                name = f"{first} {last}".strip()
                            else:
                                name = ''

                            if email and '@' in email:
                                parsed_recipients.append({
                                    'email': email,
                                    'name': name or email.split('@')[0],
                                })

                    workbook.close()

                except ImportError:
                    upload_error = "Excel support requires openpyxl. Please install it or use CSV format."
            else:
                upload_error = "Unsupported file format. Please upload a CSV or Excel (.xlsx) file."

        except Exception as e:
            logger.error(f"Error parsing recipients file: {e}")
            upload_error = f"Error parsing file: {str(e)}"

    # Handle AJAX request for file parsing preview
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' and request.method == 'POST':
        if upload_error:
            return JsonResponse({'success': False, 'error': upload_error})
        return JsonResponse({
            'success': True,
            'recipients': parsed_recipients[:100],  # Preview first 100
            'total_count': len(parsed_recipients),
            'preview_count': min(100, len(parsed_recipients)),
        })

    params = {'page': page}
    if status:
        params['status'] = status
    if campaign_type:
        params['type'] = campaign_type

    response, error = api_request('GET', '/api/v1/communications/blast-emails/', params=params)

    if response and response.status_code == 200:
        data = response.json()
        campaigns = data.get('results', [])
        stats = data.get('stats', {})
    else:
        campaigns = []
        stats = {}

    context = {
        'campaigns': campaigns,
        'stats': stats,
        'page': page,
        'parsed_recipients': parsed_recipients,
        'upload_error': upload_error,
    }
    return render(request, 'admin_portal/communications/blast_emails.html', context)


@login_required
@admin_required
def download_recipients_template(request):
    """Download an empty template for blast email recipients (CSV or XLSX)."""
    import csv
    from io import StringIO, BytesIO
    from datetime import datetime

    file_format = request.GET.get('format', 'csv').lower()

    # Define column headers
    headers = ['email', 'name', 'first_name', 'last_name']

    if file_format == 'xlsx':
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

            # Create workbook
            workbook = openpyxl.Workbook()
            sheet = workbook.active
            sheet.title = "Recipients"

            # Styling
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
            header_alignment = Alignment(horizontal="center", vertical="center")
            thin_border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )

            # Write headers with styling
            for col_idx, header in enumerate(headers, 1):
                cell = sheet.cell(row=1, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border

            # Set column widths
            column_widths = {'A': 30, 'B': 25, 'C': 15, 'D': 15}
            for col, width in column_widths.items():
                sheet.column_dimensions[col].width = width

            # Freeze header row
            sheet.freeze_panes = 'A2'

            # Add instructions sheet
            instructions_sheet = workbook.create_sheet(title="Instructions")
            instructions = [
                ["ForgeForth Africa - Blast Email Recipients Template"],
                [""],
                ["Instructions:"],
                ["1. Fill in the 'Recipients' sheet with your email list"],
                ["2. The 'email' column is required - other columns are optional"],
                ["3. You can use 'name' OR 'first_name' and 'last_name'"],
                ["4. Maximum 10,000 recipients per upload"],
                [""],
                ["Columns:"],
                ["- email: Recipient's email address (required)"],
                ["- name: Full name (optional)"],
                ["- first_name: First name only (optional)"],
                ["- last_name: Last name only (optional)"],
            ]
            for row_idx, row_data in enumerate(instructions, 1):
                for col_idx, value in enumerate(row_data, 1):
                    cell = instructions_sheet.cell(row=row_idx, column=col_idx, value=value)
                    if row_idx == 1:
                        cell.font = Font(bold=True, size=14)

            instructions_sheet.column_dimensions['A'].width = 60

            # Save to BytesIO
            output = BytesIO()
            workbook.save(output)
            output.seek(0)

            timestamp = datetime.now().strftime('%Y%m%d')
            response = HttpResponse(
                output.getvalue(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="recipients_template_{timestamp}.xlsx"'
            return response

        except ImportError:
            # Fall back to CSV if openpyxl is not available
            file_format = 'csv'

    # Default: CSV format (empty, headers only)
    output = StringIO()
    writer = csv.writer(output)

    # Header row only - no sample data
    writer.writerow(headers)

    timestamp = datetime.now().strftime('%Y%m%d')
    response = HttpResponse(output.getvalue(), content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="recipients_template_{timestamp}.csv"'

    return response


@login_required
@admin_required
def email_templates(request):
    """Manage email templates."""
    category = request.GET.get('category', '')

    params = {}
    if category:
        params['category'] = category

    response, error = api_request('GET', '/api/v1/communications/email-templates/', params=params)

    if response and response.status_code == 200:
        data = response.json()
        templates = data.get('results', [])
        stats = data.get('stats', {})
    else:
        templates = []
        stats = {}

    context = {
        'templates': templates,
        'stats': stats,
    }
    return render(request, 'admin_portal/communications/email_templates.html', context)


# ═══════════════════════════════════════════════════════════════
# ANALYTICS (analytics subsystem)
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def analytics_overview(request):
    """Analytics dashboard."""
    response, error = api_request('GET', '/api/v1/analytics/overview/')

    if response and response.status_code == 200:
        analytics_data = response.json().get('data', {})
    else:
        analytics_data = {}

    context = {'analytics': analytics_data}
    return render(request, 'admin_portal/analytics/overview.html', context)


@login_required
@admin_required
def analytics_users(request):
    """User analytics."""
    response, error = api_request('GET', '/api/v1/analytics/users/')

    if response and response.status_code == 200:
        data = response.json().get('data', {})
    else:
        data = {}

    context = {'data': data}
    return render(request, 'admin_portal/analytics/users.html', context)


@login_required
@admin_required
def analytics_engagement(request):
    """Engagement analytics."""
    response, error = api_request('GET', '/api/v1/analytics/engagement/')

    if response and response.status_code == 200:
        data = response.json().get('data', {})
    else:
        data = {}

    context = {'data': data}
    return render(request, 'admin_portal/analytics/engagement.html', context)


@login_required
@admin_required
def analytics_reports(request):
    """Analytics reports."""
    response, error = api_request('GET', '/api/v1/analytics/reports/')

    if response and response.status_code == 200:
        reports = response.json().get('results', [])
    else:
        reports = []

    context = {'reports': reports}
    return render(request, 'admin_portal/analytics/reports.html', context)


# ═══════════════════════════════════════════════════════════════
# SECURITY (security subsystem)
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
@role_required('super_admin', 'admin')
def security_dashboard(request):
    """Security dashboard."""
    response, error = api_request('GET', '/api/v1/security/stats/')

    if response and response.status_code == 200:
        stats = response.json().get('data', {})
    else:
        stats = {}

    context = {'stats': stats}
    return render(request, 'admin_portal/security/dashboard.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin')
def security_events(request):
    """View security events."""
    page = request.GET.get('page', 1)
    event_type = request.GET.get('type', '')

    params = {'page': page}
    if event_type:
        params['type'] = event_type

    response, error = api_request('GET', '/api/v1/security/events/', params=params)

    if response and response.status_code == 200:
        data = response.json()
        events = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        events = []
        total_count = 0

    context = {
        'events': events,
        'total_count': total_count,
        'event_type': event_type,
        'page': page,
    }
    return render(request, 'admin_portal/security/events.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin')
def blocked_ips(request):
    """Manage blocked IPs."""
    response, error = api_request('GET', '/api/v1/security/blocked-ips/')

    if response and response.status_code == 200:
        blocked = response.json().get('results', [])
    else:
        blocked = []

    context = {'blocked_ips': blocked}
    return render(request, 'admin_portal/security/blocked_ips.html', context)


@login_required
@admin_required
@role_required('super_admin')
def api_keys_list(request):
    """Manage API keys."""
    response, error = api_request('GET', '/api/v1/security/api-keys/')

    if response and response.status_code == 200:
        api_keys = response.json().get('results', [])
    else:
        api_keys = []

    context = {'api_keys': api_keys}
    return render(request, 'admin_portal/security/api_keys.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin')
def consent_records(request):
    """View consent records."""
    page = request.GET.get('page', 1)

    response, error = api_request('GET', '/api/v1/security/consent/', params={'page': page})

    if response and response.status_code == 200:
        data = response.json()
        records = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        records = []
        total_count = 0

    context = {
        'records': records,
        'total_count': total_count,
        'page': page,
    }
    return render(request, 'admin_portal/security/consent.html', context)


# ═══════════════════════════════════════════════════════════════
# STORAGE (storage subsystem)
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def storage_dashboard(request):
    """Storage dashboard."""
    response, error = api_request('GET', '/api/v1/storage/stats/')

    if response and response.status_code == 200:
        stats = response.json().get('data', {})
    else:
        stats = {}

    context = {'stats': stats}
    return render(request, 'admin_portal/storage/dashboard.html', context)


@login_required
@admin_required
def storage_files(request):
    """Browse storage files."""
    page = request.GET.get('page', 1)
    category = request.GET.get('category', '')

    params = {'page': page}
    if category:
        params['category'] = category

    response, error = api_request('GET', '/api/v1/storage/files/', params=params)

    if response and response.status_code == 200:
        data = response.json()
        files = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        files = []
        total_count = 0

    context = {
        'files': files,
        'total_count': total_count,
        'category': category,
        'page': page,
    }
    return render(request, 'admin_portal/storage/files.html', context)


# ═══════════════════════════════════════════════════════════════
# ADMINISTRATION (administration subsystem)
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
@role_required('super_admin')
def admin_users_list(request):
    """List admin users."""
    admin_users = AdminUser.objects.all().order_by('-created_at')
    context = {'admin_users': admin_users}
    return render(request, 'admin_portal/admin_users/list.html', context)


@login_required
@admin_required
@role_required('super_admin')
@require_http_methods(["GET", "POST"])
def admin_user_create(request):
    """Create a new admin user."""
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        role = request.POST.get('role', 'viewer')
        password = request.POST.get('password', '')

        if email and first_name and last_name and password:
            if AdminUser.objects.filter(email=email).exists():
                messages.error(request, 'An admin user with this email already exists.')
            else:
                user = AdminUser.objects.create_user(
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    role=role,
                    password=password,
                )
                log_audit(request.user, 'create', 'admin_user', user.id, f"Created admin user: {email}", request=request)
                messages.success(request, f'Admin user {email} created successfully.')
                return redirect('admin_portal:admin_users_list')
        else:
            messages.error(request, 'All fields are required.')

    context = {'role_choices': AdminUser.ROLE_CHOICES}
    return render(request, 'admin_portal/admin_users/create.html', context)


@login_required
@admin_required
@role_required('super_admin')
@require_http_methods(["GET", "POST"])
def admin_user_edit(request, admin_id):
    """Edit an admin user."""
    try:
        admin_user = AdminUser.objects.get(id=admin_id)
    except AdminUser.DoesNotExist:
        messages.error(request, 'Admin user not found.')
        return redirect('admin_portal:admin_users_list')

    if request.method == 'POST':
        admin_user.first_name = request.POST.get('first_name', admin_user.first_name).strip()
        admin_user.last_name = request.POST.get('last_name', admin_user.last_name).strip()
        admin_user.role = request.POST.get('role', admin_user.role)
        admin_user.is_active = request.POST.get('is_active') == 'on'
        admin_user.save()

        log_audit(request.user, 'update', 'admin_user', admin_id, f"Updated admin user", request=request)
        messages.success(request, 'Admin user updated successfully.')
        return redirect('admin_portal:admin_users_list')

    context = {
        'admin_user': admin_user,
        'role_choices': AdminUser.ROLE_CHOICES,
    }
    return render(request, 'admin_portal/admin_users/edit.html', context)


@login_required
@admin_required
@role_required('super_admin')
def roles_list(request):
    """List and manage roles."""
    response, error = api_request('GET', '/api/v1/administration/roles/')

    if response and response.status_code == 200:
        roles = response.json().get('results', [])
    else:
        roles = []

    context = {'roles': roles}
    return render(request, 'admin_portal/admin_users/roles.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin')
def feature_flags(request):
    """Manage feature flags."""
    response, error = api_request('GET', '/api/v1/administration/feature-flags/')

    if response and response.status_code == 200:
        flags = response.json().get('results', [])
    else:
        flags = []

    context = {'flags': flags}
    return render(request, 'admin_portal/settings/feature_flags.html', context)


# ═══════════════════════════════════════════════════════════════
# SUPPORT & TICKETS
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def support_dashboard(request):
    """Support dashboard."""
    response, error = api_request('GET', '/api/v1/administration/support/stats/')

    if response and response.status_code == 200:
        stats = response.json().get('data', {})
    else:
        stats = {}

    context = {'stats': stats}
    return render(request, 'admin_portal/support/dashboard.html', context)


@login_required
@admin_required
def support_tickets(request):
    """List support tickets."""
    page = request.GET.get('page', 1)
    status_filter = request.GET.get('status', '')

    params = {'page': page}
    if status_filter:
        params['status'] = status_filter

    response, error = api_request('GET', '/api/v1/administration/support/tickets/', params=params)

    if response and response.status_code == 200:
        data = response.json()
        tickets = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        tickets = []
        total_count = 0

    context = {
        'tickets': tickets,
        'total_count': total_count,
        'status_filter': status_filter,
        'page': page,
    }
    return render(request, 'admin_portal/support/tickets.html', context)


@login_required
@admin_required
def support_ticket_detail(request, ticket_id):
    """View ticket details."""
    response, error = api_request('GET', f'/api/v1/administration/support/tickets/{ticket_id}/')

    if response and response.status_code == 200:
        ticket = response.json().get('data', {})
    else:
        messages.error(request, 'Ticket not found.')
        return redirect('admin_portal:support_tickets')

    context = {'ticket': ticket}
    return render(request, 'admin_portal/support/ticket_detail.html', context)


# ═══════════════════════════════════════════════════════════════
# ANNOUNCEMENTS
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
@role_required('super_admin', 'admin', 'moderator')
def announcements_list(request):
    """List all announcements."""
    announcements = Announcement.objects.all().order_by('-created_at')
    paginator = Paginator(announcements, 20)
    page = request.GET.get('page', 1)
    announcements_page = paginator.get_page(page)

    context = {'announcements': announcements_page}
    return render(request, 'admin_portal/announcements/list.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin', 'moderator')
@require_http_methods(["GET", "POST"])
def announcement_create(request):
    """Create a new announcement."""
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        message = request.POST.get('message', '').strip()
        announcement_type = request.POST.get('type', 'info')
        target = request.POST.get('target', 'all')
        is_dismissible = request.POST.get('is_dismissible') == 'on'
        ends_at = request.POST.get('ends_at') or None

        if title and message:
            announcement = Announcement.objects.create(
                title=title,
                message=message,
                announcement_type=announcement_type,
                target=target,
                is_dismissible=is_dismissible,
                ends_at=ends_at,
                created_by=request.user,
            )
            log_audit(request.user, 'create', 'announcement', announcement.id, f"Created announcement: {title}", request=request)
            messages.success(request, 'Announcement created successfully.')
            return redirect('admin_portal:announcements_list')
        else:
            messages.error(request, 'Title and message are required.')

    return render(request, 'admin_portal/announcements/create.html')


@login_required
@admin_required
@role_required('super_admin', 'admin', 'moderator')
@require_http_methods(["GET", "POST"])
def announcement_edit(request, ann_id):
    """Edit an announcement."""
    try:
        announcement = Announcement.objects.get(id=ann_id)
    except Announcement.DoesNotExist:
        messages.error(request, 'Announcement not found.')
        return redirect('admin_portal:announcements_list')

    if request.method == 'POST':
        announcement.title = request.POST.get('title', announcement.title).strip()
        announcement.message = request.POST.get('message', announcement.message).strip()
        announcement.announcement_type = request.POST.get('type', announcement.announcement_type)
        announcement.target = request.POST.get('target', announcement.target)
        announcement.is_dismissible = request.POST.get('is_dismissible') == 'on'
        announcement.is_active = request.POST.get('is_active') == 'on'
        announcement.save()

        log_audit(request.user, 'update', 'announcement', ann_id, 'Updated announcement', request=request)
        messages.success(request, 'Announcement updated successfully.')
        return redirect('admin_portal:announcements_list')

    context = {'announcement': announcement}
    return render(request, 'admin_portal/announcements/edit.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin')
@require_POST
def announcement_delete(request, ann_id):
    """Delete an announcement."""
    try:
        announcement = Announcement.objects.get(id=ann_id)
        announcement.delete()
        log_audit(request.user, 'delete', 'announcement', ann_id, 'Deleted announcement', request=request)
        messages.success(request, 'Announcement deleted.')
    except Announcement.DoesNotExist:
        messages.error(request, 'Announcement not found.')

    return redirect('admin_portal:announcements_list')


# ═══════════════════════════════════════════════════════════════
# SYSTEM SETTINGS
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
@role_required('super_admin', 'admin')
def settings_view(request):
    """System settings overview."""
    settings_list = SystemSetting.objects.all().order_by('key')
    context = {'settings_list': settings_list}
    return render(request, 'admin_portal/settings/index.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin')
@require_http_methods(["GET", "POST"])
def settings_general(request):
    """General settings."""
    if request.method == 'POST':
        for key in request.POST:
            if key.startswith('setting_'):
                setting_key = key.replace('setting_', '')
                try:
                    setting = SystemSetting.objects.get(key=setting_key)
                    old_value = setting.value
                    setting.value = request.POST[key]
                    setting.updated_by = request.user
                    setting.save()
                    log_audit(request.user, 'update', 'setting', setting_key, 'Updated setting', request=request,
                              old_values={'value': old_value}, new_values={'value': setting.value})
                except SystemSetting.DoesNotExist:
                    pass
        messages.success(request, 'Settings saved successfully.')
        return redirect('admin_portal:settings_general')

    settings_list = SystemSetting.objects.filter(key__startswith='general_').order_by('key')
    context = {'settings_list': settings_list}
    return render(request, 'admin_portal/settings/general.html', context)


@login_required
@admin_required
@role_required('super_admin')
@require_http_methods(["GET", "POST"])
def settings_email(request):
    """Email settings."""
    if request.method == 'POST':
        for key in request.POST:
            if key.startswith('setting_'):
                setting_key = key.replace('setting_', '')
                try:
                    setting = SystemSetting.objects.get(key=setting_key)
                    setting.value = request.POST[key]
                    setting.updated_by = request.user
                    setting.save()
                except SystemSetting.DoesNotExist:
                    pass
        messages.success(request, 'Email settings saved.')
        return redirect('admin_portal:settings_email')

    settings_list = SystemSetting.objects.filter(key__startswith='email_').order_by('key')
    context = {'settings_list': settings_list}
    return render(request, 'admin_portal/settings/email.html', context)


@login_required
@admin_required
@role_required('super_admin')
@require_http_methods(["GET", "POST"])
def settings_security(request):
    """Security settings."""
    if request.method == 'POST':
        for key in request.POST:
            if key.startswith('setting_'):
                setting_key = key.replace('setting_', '')
                try:
                    setting = SystemSetting.objects.get(key=setting_key)
                    setting.value = request.POST[key]
                    setting.updated_by = request.user
                    setting.save()
                except SystemSetting.DoesNotExist:
                    pass
        messages.success(request, 'Security settings saved.')
        return redirect('admin_portal:settings_security')

    settings_list = SystemSetting.objects.filter(key__startswith='security_').order_by('key')
    context = {'settings_list': settings_list}
    return render(request, 'admin_portal/settings/security.html', context)


@login_required
@admin_required
@role_required('super_admin')
def settings_integrations(request):
    """Integration settings."""
    settings_list = SystemSetting.objects.filter(key__startswith='integration_').order_by('key')
    context = {'settings_list': settings_list}
    return render(request, 'admin_portal/settings/integrations.html', context)


@login_required
@admin_required
@role_required('super_admin')
def settings_admins(request):
    """Admin users management in settings."""
    admin_users = AdminUser.objects.all().order_by('-is_active', 'last_name')

    context = {
        'admin_users': admin_users,
        'total_admins': admin_users.count(),
        'active_admins': admin_users.filter(is_active=True).count(),
        'super_admins': admin_users.filter(role='super_admin').count(),
        'logged_in_today': AdminLoginHistory.objects.filter(
            logged_in_at__date=timezone.now().date()
        ).values('user').distinct().count(),
    }
    return render(request, 'admin_portal/settings/admins.html', context)


@login_required
@admin_required
@role_required('super_admin', 'admin')
def settings_system(request):
    """System settings and configuration."""
    if request.method == 'POST':
        for key in request.POST:
            if key.startswith('setting_'):
                setting_key = key.replace('setting_', '')
                try:
                    setting = SystemSetting.objects.get(key=setting_key)
                    setting.value = request.POST[key]
                    setting.updated_by = request.user
                    setting.save()
                except SystemSetting.DoesNotExist:
                    pass
        messages.success(request, 'System settings saved.')
        return redirect('admin_portal:settings_system')

    settings_list = SystemSetting.objects.filter(key__startswith='system_').order_by('key')
    context = {'settings_list': settings_list}
    return render(request, 'admin_portal/settings/system.html', context)


# ═══════════════════════════════════════════════════════════════
# AUDIT LOGS
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
@role_required('super_admin', 'admin')
def audit_logs(request):
    """View audit logs."""
    logs = AdminAuditLog.objects.select_related('user').all()

    action_filter = request.GET.get('action', '')
    user_filter = request.GET.get('user', '')
    resource_filter = request.GET.get('resource', '')

    if action_filter:
        logs = logs.filter(action=action_filter)
    if user_filter:
        logs = logs.filter(user__email__icontains=user_filter)
    if resource_filter:
        logs = logs.filter(resource_type__icontains=resource_filter)

    paginator = Paginator(logs, 50)
    page = request.GET.get('page', 1)
    logs_page = paginator.get_page(page)

    context = {
        'logs': logs_page,
        'action_filter': action_filter,
        'user_filter': user_filter,
        'resource_filter': resource_filter,
        'action_choices': AdminAuditLog.ACTION_CHOICES,
    }
    return render(request, 'admin_portal/audit/logs.html', context)


@login_required
@admin_required
@role_required('super_admin')
def audit_export(request):
    """Export audit logs."""
    import csv
    from django.http import HttpResponse

    logs = AdminAuditLog.objects.select_related('user').all()[:1000]

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="audit_logs.csv"'

    writer = csv.writer(response)
    writer.writerow(['Timestamp', 'User', 'Action', 'Resource Type', 'Resource ID', 'Description', 'IP Address'])

    for log in logs:
        writer.writerow([
            log.created_at.isoformat(),
            log.user.email if log.user else 'System',
            log.action,
            log.resource_type,
            log.resource_id,
            log.description,
            log.ip_address,
        ])

    return response


# ═══════════════════════════════════════════════════════════════
# REPORTS
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def reports_index(request):
    """Reports index."""
    return render(request, 'admin_portal/reports/index.html')


@login_required
@admin_required
def reports_users(request):
    """Users report."""
    response, error = api_request('GET', '/api/v1/analytics/reports/users/')

    if response and response.status_code == 200:
        data = response.json().get('data', {})
    else:
        data = {}

    context = {'data': data}
    return render(request, 'admin_portal/reports/users.html', context)


@login_required
@admin_required
def reports_organizations(request):
    """Organizations report."""
    response, error = api_request('GET', '/api/v1/analytics/reports/organizations/')

    if response and response.status_code == 200:
        data = response.json().get('data', {})
    else:
        data = {}

    context = {'data': data}
    return render(request, 'admin_portal/reports/organizations.html', context)


@login_required
@admin_required
def reports_applications(request):
    """Applications report."""
    response, error = api_request('GET', '/api/v1/analytics/reports/applications/')

    if response and response.status_code == 200:
        data = response.json().get('data', {})
    else:
        data = {}

    context = {'data': data}
    return render(request, 'admin_portal/reports/applications.html', context)


@login_required
@admin_required
def reports_export(request):
    """Export reports."""
    report_type = request.GET.get('type', 'all')

    response, error = api_request('GET', f'/api/v1/analytics/reports/export/?type={report_type}')

    if response and response.status_code == 200:
        return HttpResponse(
            response.content,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            headers={'Content-Disposition': f'attachment; filename="report_{report_type}.xlsx"'}
        )

    messages.error(request, 'Failed to generate report.')
    return redirect('admin_portal:reports_index')


# ═══════════════════════════════════════════════════════════════
# WEBSITE MANAGEMENT
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
def website_dashboard(request):
    """Website management dashboard."""
    response, error = api_request('GET', '/api/v1/website/stats/')

    if response and response.status_code == 200:
        stats = response.json().get('data', {})
    else:
        stats = {}

    context = {'stats': stats}
    return render(request, 'admin_portal/website/dashboard.html', context)


@login_required
@admin_required
def website_waitlist(request):
    """Manage waitlist entries."""
    page = request.GET.get('page', 1)

    response, error = api_request('GET', '/api/v1/website/waitlist/', params={'page': page})

    if response and response.status_code == 200:
        data = response.json()
        entries = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        entries = []
        total_count = 0

    context = {
        'entries': entries,
        'total_count': total_count,
        'page': page,
    }
    return render(request, 'admin_portal/website/waitlist.html', context)


@login_required
@admin_required
def website_partners(request):
    """Manage partner registrations."""
    page = request.GET.get('page', 1)

    response, error = api_request('GET', '/api/v1/website/partners/', params={'page': page})

    if response and response.status_code == 200:
        data = response.json()
        partners = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        partners = []
        total_count = 0

    context = {
        'partners': partners,
        'total_count': total_count,
        'page': page,
    }
    return render(request, 'admin_portal/website/partners.html', context)


@login_required
@admin_required
def website_contacts(request):
    """Manage contact messages."""
    page = request.GET.get('page', 1)

    response, error = api_request('GET', '/api/v1/website/contacts/', params={'page': page})

    if response and response.status_code == 200:
        data = response.json()
        contacts = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        contacts = []
        total_count = 0

    context = {
        'contacts': contacts,
        'total_count': total_count,
        'page': page,
    }
    return render(request, 'admin_portal/website/contacts.html', context)


@login_required
@admin_required
def website_blog(request):
    """Manage blog posts."""
    page = request.GET.get('page', 1)

    response, error = api_request('GET', '/api/v1/website/blog/', params={'page': page})

    if response and response.status_code == 200:
        data = response.json()
        posts = data.get('results', [])
        total_count = data.get('count', 0)
    else:
        posts = []
        total_count = 0

    context = {
        'posts': posts,
        'total_count': total_count,
        'page': page,
    }
    return render(request, 'admin_portal/website/blog.html', context)


# ═══════════════════════════════════════════════════════════════
# DEVOPS
# ═══════════════════════════════════════════════════════════════

@login_required
@admin_required
@role_required('super_admin')
def devops_dashboard(request):
    """DevOps dashboard."""
    subsystem_status = get_subsystem_status()

    context = {'subsystem_status': subsystem_status}
    return render(request, 'admin_portal/devops/dashboard.html', context)


@login_required
@admin_required
@role_required('super_admin')
def devops_services(request):
    """Manage services."""
    services = [
        {'name': 'API Service', 'port': 9001, 'url': settings.API_SERVICE_URL},
        {'name': 'Website', 'port': 9880, 'url': settings.MAIN_WEBSITE_URL},
        {'name': 'Talent Portal', 'port': 9003, 'url': settings.TALENT_PORTAL_URL},
        {'name': 'Admin Service', 'port': 9002, 'url': 'http://localhost:9002'},
    ]

    for service in services:
        try:
            response = requests.get(f"{service['url']}/health/", timeout=3)
            service['status'] = 'healthy' if response.status_code == 200 else 'unhealthy'
        except:
            service['status'] = 'offline'

    context = {'services': services}
    return render(request, 'admin_portal/devops/services.html', context)


@login_required
@admin_required
@role_required('super_admin')
def devops_logs(request):
    """View system logs."""
    log_type = request.GET.get('type', 'app')
    lines = int(request.GET.get('lines', 100))

    response, error = api_request('GET', f'/api/v1/devops/logs/?type={log_type}&lines={lines}')

    if response and response.status_code == 200:
        logs = response.json().get('logs', [])
    else:
        logs = []

    context = {
        'logs': logs,
        'log_type': log_type,
        'lines': lines,
    }
    return render(request, 'admin_portal/devops/logs.html', context)


@login_required
@admin_required
@role_required('super_admin')
def devops_deployments(request):
    """View deployment history."""
    response, error = api_request('GET', '/api/v1/devops/deployments/')

    if response and response.status_code == 200:
        deployments = response.json().get('results', [])
    else:
        deployments = []

    context = {'deployments': deployments}
    return render(request, 'admin_portal/devops/deployments.html', context)


# ═══════════════════════════════════════════════════════════════
# HEALTH CHECK
# ═══════════════════════════════════════════════════════════════

@require_GET
def health_check(request):
    """Health check endpoint."""
    return JsonResponse({
        'status': 'healthy',
        'service': 'admin_service',
        'version': settings.ADMIN_PORTAL_VERSION,
        'timestamp': timezone.now().isoformat(),
    })

