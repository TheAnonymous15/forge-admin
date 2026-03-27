# -*- coding: utf-8 -*-
"""
Admin Portal - Context Processors
==================================
Provides navigation menu and global context for all templates.
"""
from django.conf import settings


def admin_navigation(request):
    """
    Provide the comprehensive navigation menu for all subsystems.
    The admin controls all subsystems from this central dashboard.
    """

    # Main navigation structure - organized by subsystem
    navigation = {
        'main_menu': [
            {
                'name': 'Dashboard',
                'icon': 'dashboard',
                'url': 'admin_portal:dashboard',
                'active_patterns': ['dashboard'],
            },
        ],

        'subsystems': [
            # ─────────────────────────────────────────────────────
            # User & Identity Management
            # ─────────────────────────────────────────────────────
            {
                'name': 'User Management',
                'icon': 'users',
                'subsystem': 'accounts',
                'description': 'Manage platform users and authentication',
                'items': [
                    {'name': 'All Users', 'url': 'admin_portal:users_list', 'icon': 'user-group'},
                    {'name': 'Pending Verifications', 'url': 'admin_portal:users_list', 'params': '?status=pending', 'icon': 'clock'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # Talent Profiles
            # ─────────────────────────────────────────────────────
            {
                'name': 'Talent Profiles',
                'icon': 'identification',
                'subsystem': 'profiles',
                'description': 'Manage talent profiles and verifications',
                'items': [
                    {'name': 'All Talents', 'url': 'admin_portal:talents_list', 'icon': 'users'},
                    {'name': 'Pending Verification', 'url': 'admin_portal:talents_list', 'params': '?verified=false', 'icon': 'shield-check'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # Organizations
            # ─────────────────────────────────────────────────────
            {
                'name': 'Organizations',
                'icon': 'office-building',
                'subsystem': 'organizations',
                'description': 'Manage organizations and opportunities',
                'items': [
                    {'name': 'All Organizations', 'url': 'admin_portal:organizations_list', 'icon': 'building-office'},
                    {'name': 'Opportunities', 'url': 'admin_portal:opportunities_list', 'icon': 'briefcase'},
                    {'name': 'Pending Approval', 'url': 'admin_portal:organizations_list', 'params': '?status=pending', 'icon': 'clock'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # Applications
            # ─────────────────────────────────────────────────────
            {
                'name': 'Applications',
                'icon': 'document-text',
                'subsystem': 'applications',
                'description': 'Monitor job applications and workflows',
                'items': [
                    {'name': 'All Applications', 'url': 'admin_portal:applications_list', 'icon': 'document-duplicate'},
                    {'name': 'Pending Review', 'url': 'admin_portal:applications_list', 'params': '?status=pending', 'icon': 'clock'},
                    {'name': 'Under Review', 'url': 'admin_portal:applications_list', 'params': '?status=reviewing', 'icon': 'eye'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # Media & Documents
            # ─────────────────────────────────────────────────────
            {
                'name': 'Media & Documents',
                'icon': 'photograph',
                'subsystem': 'media',
                'description': 'Manage uploaded files and documents',
                'items': [
                    {'name': 'All Media', 'url': 'admin_portal:media_list', 'icon': 'photo'},
                    {'name': 'Documents', 'url': 'admin_portal:documents_list', 'icon': 'document'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # Intelligence
            # ─────────────────────────────────────────────────────
            {
                'name': 'Intelligence',
                'icon': 'light-bulb',
                'subsystem': 'intelligence',
                'description': 'AI/ML features, skill extraction, CV parsing',
                'items': [
                    {'name': 'Dashboard', 'url': 'admin_portal:intelligence_dashboard', 'icon': 'chart-bar'},
                    {'name': 'Skills Taxonomy', 'url': 'admin_portal:skills_taxonomy', 'icon': 'tag'},
                    {'name': 'CV Parsing Logs', 'url': 'admin_portal:cv_parsing_logs', 'icon': 'document-search'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # Matching Engine
            # ─────────────────────────────────────────────────────
            {
                'name': 'Matching Engine',
                'icon': 'link',
                'subsystem': 'matching',
                'description': 'Talent-opportunity matching and recommendations',
                'items': [
                    {'name': 'Dashboard', 'url': 'admin_portal:matching_dashboard', 'icon': 'chart-pie'},
                    {'name': 'Match Scores', 'url': 'admin_portal:match_scores', 'icon': 'calculator'},
                    {'name': 'Recommendations', 'url': 'admin_portal:recommendations_list', 'icon': 'sparkles'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # Communications
            # ─────────────────────────────────────────────────────
            {
                'name': 'Communications',
                'icon': 'chat-bubble-left-right',
                'subsystem': 'communications',
                'description': 'Notifications, emails, and messaging',
                'items': [
                    {'name': 'Dashboard', 'url': 'admin_portal:communications_dashboard', 'icon': 'chart-bar'},
                    {'name': 'Notifications', 'url': 'admin_portal:notifications_list', 'icon': 'bell'},
                    {'name': 'Email Logs', 'url': 'admin_portal:email_logs', 'icon': 'envelope'},
                    {'name': 'Messages', 'url': 'admin_portal:messages_list', 'icon': 'chat-bubble-left'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # Analytics
            # ─────────────────────────────────────────────────────
            {
                'name': 'Analytics',
                'icon': 'chart-bar',
                'subsystem': 'analytics',
                'description': 'Platform analytics and reporting',
                'items': [
                    {'name': 'Overview', 'url': 'admin_portal:analytics_overview', 'icon': 'presentation-chart-line'},
                    {'name': 'User Analytics', 'url': 'admin_portal:analytics_users', 'icon': 'users'},
                    {'name': 'Engagement', 'url': 'admin_portal:analytics_engagement', 'icon': 'cursor-arrow-rays'},
                    {'name': 'Reports', 'url': 'admin_portal:analytics_reports', 'icon': 'document-chart-bar'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # Security
            # ─────────────────────────────────────────────────────
            {
                'name': 'Security',
                'icon': 'shield-check',
                'subsystem': 'security',
                'description': 'Security monitoring and compliance',
                'items': [
                    {'name': 'Dashboard', 'url': 'admin_portal:security_dashboard', 'icon': 'shield-exclamation'},
                    {'name': 'Security Events', 'url': 'admin_portal:security_events', 'icon': 'exclamation-triangle'},
                    {'name': 'Blocked IPs', 'url': 'admin_portal:blocked_ips', 'icon': 'no-symbol'},
                    {'name': 'API Keys', 'url': 'admin_portal:api_keys_list', 'icon': 'key'},
                    {'name': 'Consent Records', 'url': 'admin_portal:consent_records', 'icon': 'clipboard-document-check'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # Storage
            # ─────────────────────────────────────────────────────
            {
                'name': 'Storage',
                'icon': 'server',
                'subsystem': 'storage',
                'description': 'File storage management',
                'items': [
                    {'name': 'Dashboard', 'url': 'admin_portal:storage_dashboard', 'icon': 'chart-bar'},
                    {'name': 'Browse Files', 'url': 'admin_portal:storage_files', 'icon': 'folder-open'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # Website Management
            # ─────────────────────────────────────────────────────
            {
                'name': 'Website',
                'icon': 'globe-alt',
                'subsystem': 'website',
                'description': 'Manage website content and registrations',
                'items': [
                    {'name': 'Dashboard', 'url': 'admin_portal:website_dashboard', 'icon': 'home'},
                    {'name': 'Waitlist', 'url': 'admin_portal:website_waitlist', 'icon': 'queue-list'},
                    {'name': 'Partners', 'url': 'admin_portal:website_partners', 'icon': 'building-office-2'},
                    {'name': 'Contact Messages', 'url': 'admin_portal:website_contacts', 'icon': 'envelope'},
                    {'name': 'Blog Posts', 'url': 'admin_portal:website_blog', 'icon': 'newspaper'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # Support
            # ─────────────────────────────────────────────────────
            {
                'name': 'Support',
                'icon': 'lifebuoy',
                'subsystem': 'support',
                'description': 'Customer support and tickets',
                'items': [
                    {'name': 'Dashboard', 'url': 'admin_portal:support_dashboard', 'icon': 'chart-bar'},
                    {'name': 'Tickets', 'url': 'admin_portal:support_tickets', 'icon': 'ticket'},
                ],
            },
        ],

        'administration': [
            # ─────────────────────────────────────────────────────
            # Administration
            # ─────────────────────────────────────────────────────
            {
                'name': 'Administration',
                'icon': 'cog-6-tooth',
                'subsystem': 'administration',
                'description': 'Admin users, roles, and platform settings',
                'items': [
                    {'name': 'Admin Users', 'url': 'admin_portal:admin_users_list', 'icon': 'user-circle'},
                    {'name': 'Roles & Permissions', 'url': 'admin_portal:roles_list', 'icon': 'lock-closed'},
                    {'name': 'Feature Flags', 'url': 'admin_portal:feature_flags', 'icon': 'flag'},
                    {'name': 'Announcements', 'url': 'admin_portal:announcements_list', 'icon': 'megaphone'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # System Settings
            # ─────────────────────────────────────────────────────
            {
                'name': 'Settings',
                'icon': 'adjustments-horizontal',
                'subsystem': 'settings',
                'description': 'Platform configuration',
                'items': [
                    {'name': 'General', 'url': 'admin_portal:settings_general', 'icon': 'cog'},
                    {'name': 'Email', 'url': 'admin_portal:settings_email', 'icon': 'envelope'},
                    {'name': 'Security', 'url': 'admin_portal:settings_security', 'icon': 'shield-check'},
                    {'name': 'Integrations', 'url': 'admin_portal:settings_integrations', 'icon': 'puzzle-piece'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # DevOps
            # ─────────────────────────────────────────────────────
            {
                'name': 'DevOps',
                'icon': 'server-stack',
                'subsystem': 'devops',
                'description': 'Infrastructure and deployments',
                'items': [
                    {'name': 'Dashboard', 'url': 'admin_portal:devops_dashboard', 'icon': 'rectangle-stack'},
                    {'name': 'Services', 'url': 'admin_portal:devops_services', 'icon': 'cube'},
                    {'name': 'System Logs', 'url': 'admin_portal:devops_logs', 'icon': 'document-text'},
                    {'name': 'Deployments', 'url': 'admin_portal:devops_deployments', 'icon': 'rocket-launch'},
                ],
            },

            # ─────────────────────────────────────────────────────
            # Audit & Reports
            # ─────────────────────────────────────────────────────
            {
                'name': 'Audit & Reports',
                'icon': 'clipboard-document-list',
                'subsystem': 'audit',
                'description': 'Audit logs and reports',
                'items': [
                    {'name': 'Audit Logs', 'url': 'admin_portal:audit_logs', 'icon': 'list-bullet'},
                    {'name': 'Reports', 'url': 'admin_portal:reports_index', 'icon': 'document-chart-bar'},
                ],
            },
        ],
    }

    return {
        'navigation': navigation,
        'admin_portal_version': getattr(settings, 'ADMIN_PORTAL_VERSION', '1.0.0'),
        'site_name': 'ForgeForth Africa Admin',
    }


def portal_context(request):
    """
    Provide additional portal context.
    """
    context = admin_navigation(request)

    # Add user role info if authenticated
    if request.user.is_authenticated:
        context['user_role'] = getattr(request.user, 'role', 'viewer')
        context['is_super_admin'] = getattr(request.user, 'role', '') == 'super_admin'

    return context


def admin_context(request):
    """
    Global context for admin templates.
    """
    from datetime import datetime

    context = {
        'current_year': datetime.now().year,
        'site_name': 'ForgeForth Africa Admin',
        'portal_version': getattr(settings, 'ADMIN_PORTAL_VERSION', '1.0.0'),
    }

    # Add navigation context
    nav_context = admin_navigation(request)
    context.update(nav_context)

    # Add user info if authenticated
    if request.user.is_authenticated:
        context['user_role'] = getattr(request.user, 'role', 'viewer')
        context['is_super_admin'] = getattr(request.user, 'role', '') == 'super_admin'

    return context


