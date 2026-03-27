# -*- coding: utf-8 -*-
"""
Admin Portal - URL Configuration
================================
"""
from django.urls import path
from . import views

app_name = 'admin_portal'

urlpatterns = [
    # ─────────────────────────────────────────────────────────
    # Authentication
    # ─────────────────────────────────────────────────────────
    path('', views.dashboard, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('health/', views.health_check, name='health'),

    # ─────────────────────────────────────────────────────────
    # Dashboard
    # ─────────────────────────────────────────────────────────
    path('dashboard/', views.dashboard, name='dashboard'),

    # ─────────────────────────────────────────────────────────
    # User Management (accounts subsystem)
    # ─────────────────────────────────────────────────────────
    path('users/', views.users_list, name='users_list'),
    path('users/<uuid:user_id>/', views.user_detail, name='user_detail'),
    path('users/<uuid:user_id>/edit/', views.user_edit, name='user_edit'),
    path('users/<uuid:user_id>/toggle-status/', views.user_toggle_status, name='user_toggle_status'),
    path('users/<uuid:user_id>/reset-password/', views.user_reset_password, name='user_reset_password'),

    # ─────────────────────────────────────────────────────────
    # Talent Profiles (profiles subsystem)
    # ─────────────────────────────────────────────────────────
    path('talents/', views.talents_list, name='talents_list'),
    path('talents/<uuid:profile_id>/', views.talent_detail, name='talent_detail'),
    path('talents/<uuid:profile_id>/verify/', views.talent_verify, name='talent_verify'),

    # ─────────────────────────────────────────────────────────
    # Organizations (organizations subsystem)
    # ─────────────────────────────────────────────────────────
    path('organizations/', views.organizations_list, name='organizations_list'),
    path('organizations/<uuid:org_id>/', views.organization_detail, name='organization_detail'),
    path('organizations/<uuid:org_id>/verify/', views.organization_verify, name='organization_verify'),
    path('organizations/<uuid:org_id>/toggle-status/', views.organization_toggle_status, name='organization_toggle_status'),

    # ─────────────────────────────────────────────────────────
    # Opportunities (organizations subsystem)
    # ─────────────────────────────────────────────────────────
    path('opportunities/', views.opportunities_list, name='opportunities_list'),
    path('opportunities/<uuid:opp_id>/', views.opportunity_detail, name='opportunity_detail'),
    path('opportunities/<uuid:opp_id>/toggle-status/', views.opportunity_toggle_status, name='opportunity_toggle_status'),

    # ─────────────────────────────────────────────────────────
    # Applications (applications subsystem)
    # ─────────────────────────────────────────────────────────
    path('applications/', views.applications_list, name='applications_list'),
    path('applications/<uuid:app_id>/', views.application_detail, name='application_detail'),

    # ─────────────────────────────────────────────────────────
    # Media & Documents (media subsystem)
    # ─────────────────────────────────────────────────────────
    path('media/', views.media_list, name='media_list'),
    path('media/<uuid:media_id>/', views.media_detail, name='media_detail'),
    path('documents/', views.documents_list, name='documents_list'),

    # ─────────────────────────────────────────────────────────
    # Intelligence (intelligence subsystem)
    # ─────────────────────────────────────────────────────────
    path('intelligence/', views.intelligence_dashboard, name='intelligence_dashboard'),
    path('intelligence/skills/', views.skills_taxonomy, name='skills_taxonomy'),
    path('intelligence/cv-parsing/', views.cv_parsing_logs, name='cv_parsing_logs'),

    # ─────────────────────────────────────────────────────────
    # Matching (matching subsystem)
    # ─────────────────────────────────────────────────────────
    path('matching/', views.matching_dashboard, name='matching_dashboard'),
    path('matching/scores/', views.match_scores, name='match_scores'),
    path('matching/recommendations/', views.recommendations_list, name='recommendations_list'),

    # ─────────────────────────────────────────────────────────
    # Communications (communications subsystem)
    # ─────────────────────────────────────────────────────────
    path('communications/', views.communications_dashboard, name='communications_dashboard'),
    path('communications/notifications/', views.notifications_list, name='notifications_list'),
    path('communications/push/', views.push_notifications, name='push_notifications'),
    path('communications/emails/', views.email_logs, name='email_logs'),
    path('communications/messages/', views.messages_list, name='messages_list'),
    path('communications/newsletters/', views.newsletters, name='newsletters'),
    path('communications/blast-emails/', views.blast_emails, name='blast_emails'),
    path('communications/blast-emails/download-template/', views.download_recipients_template, name='download_recipients_template'),
    path('communications/templates/', views.email_templates, name='email_templates'),

    # ─────────────────────────────────────────────────────────
    # Analytics (analytics subsystem)
    # ─────────────────────────────────────────────────────────
    path('analytics/', views.analytics_overview, name='analytics_overview'),
    path('analytics/users/', views.analytics_users, name='analytics_users'),
    path('analytics/engagement/', views.analytics_engagement, name='analytics_engagement'),
    path('analytics/reports/', views.analytics_reports, name='analytics_reports'),

    # ─────────────────────────────────────────────────────────
    # Security (security subsystem)
    # ─────────────────────────────────────────────────────────
    path('security/', views.security_dashboard, name='security_dashboard'),
    path('security/events/', views.security_events, name='security_events'),
    path('security/blocked-ips/', views.blocked_ips, name='blocked_ips'),
    path('security/api-keys/', views.api_keys_list, name='api_keys_list'),
    path('security/consent/', views.consent_records, name='consent_records'),

    # ─────────────────────────────────────────────────────────
    # Storage (storage subsystem)
    # ─────────────────────────────────────────────────────────
    path('storage/', views.storage_dashboard, name='storage_dashboard'),
    path('storage/files/', views.storage_files, name='storage_files'),

    # ─────────────────────────────────────────────────────────
    # Administration (administration subsystem)
    # ─────────────────────────────────────────────────────────
    path('admin-users/', views.admin_users_list, name='admin_users_list'),
    path('admin-users/create/', views.admin_user_create, name='admin_user_create'),
    path('admin-users/<uuid:admin_id>/edit/', views.admin_user_edit, name='admin_user_edit'),
    path('roles/', views.roles_list, name='roles_list'),
    path('feature-flags/', views.feature_flags, name='feature_flags'),

    # ─────────────────────────────────────────────────────────
    # Support & Tickets
    # ─────────────────────────────────────────────────────────
    path('support/', views.support_dashboard, name='support_dashboard'),
    path('support/tickets/', views.support_tickets, name='support_tickets'),
    path('support/tickets/<uuid:ticket_id>/', views.support_ticket_detail, name='support_ticket_detail'),

    # ─────────────────────────────────────────────────────────
    # Announcements
    # ─────────────────────────────────────────────────────────
    path('announcements/', views.announcements_list, name='announcements_list'),
    path('announcements/create/', views.announcement_create, name='announcement_create'),
    path('announcements/<uuid:ann_id>/edit/', views.announcement_edit, name='announcement_edit'),
    path('announcements/<uuid:ann_id>/delete/', views.announcement_delete, name='announcement_delete'),

    # ─────────────────────────────────────────────────────────
    # System Settings
    # ─────────────────────────────────────────────────────────
    path('settings/', views.settings_view, name='settings'),
    path('settings/general/', views.settings_general, name='settings_general'),
    path('settings/admins/', views.settings_admins, name='settings_admins'),
    path('settings/system/', views.settings_system, name='settings_system'),
    path('settings/email/', views.settings_email, name='settings_email'),
    path('settings/security/', views.settings_security, name='settings_security'),
    path('settings/integrations/', views.settings_integrations, name='settings_integrations'),

    # ─────────────────────────────────────────────────────────
    # Audit Logs
    # ─────────────────────────────────────────────────────────
    path('audit/', views.audit_logs, name='audit_logs'),
    path('audit/export/', views.audit_export, name='audit_export'),

    # ─────────────────────────────────────────────────────────
    # Reports
    # ─────────────────────────────────────────────────────────
    path('reports/', views.reports_index, name='reports_index'),
    path('reports/users/', views.reports_users, name='reports_users'),
    path('reports/organizations/', views.reports_organizations, name='reports_organizations'),
    path('reports/applications/', views.reports_applications, name='reports_applications'),
    path('reports/export/', views.reports_export, name='reports_export'),

    # ─────────────────────────────────────────────────────────
    # Website Management
    # ─────────────────────────────────────────────────────────
    path('website/', views.website_dashboard, name='website_dashboard'),
    path('website/waitlist/', views.website_waitlist, name='website_waitlist'),
    path('website/partners/', views.website_partners, name='website_partners'),
    path('website/contacts/', views.website_contacts, name='website_contacts'),
    path('website/blog/', views.website_blog, name='website_blog'),

    # ─────────────────────────────────────────────────────────
    # DevOps
    # ─────────────────────────────────────────────────────────
    path('devops/', views.devops_dashboard, name='devops_dashboard'),
    path('devops/services/', views.devops_services, name='devops_services'),
    path('devops/logs/', views.devops_logs, name='devops_logs'),
    path('devops/deployments/', views.devops_deployments, name='devops_deployments'),

    # ─────────────────────────────────────────────────────────
    # Service Access Management
    # ─────────────────────────────────────────────────────────
    path('service-access/', views.service_access_requests, name='service_access_requests'),
    path('service-access/api-users/', views.api_service_users, name='api_service_users'),
    path('service-access/data-layer-users/', views.data_layer_users, name='data_layer_users'),
]

