from django.contrib import admin
from django.urls import path
from api import views
from api import admin_views
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render


def serve_report(request):
    return render(request, 'report.html')


urlpatterns = [
    path('admin/', admin.site.urls),

    # ── User-facing pages ──────────────────────────────────────
    path('', lambda request: __import__('django.shortcuts', fromlist=['redirect']).redirect('report')),
    path('report', serve_report, name='report'),
    path('status', views.serve_status, name='status'),

    # ── User complaint APIs ────────────────────────────────────
    path('api/report', views.submit_report, name='submit_report'),
    path('api/status/<str:ref_id>', views.check_status, name='check_status'),
    path('api/complaints/flat/<str:flat_id>', views.complaints_by_flat, name='complaints_by_flat'),

    # ── QR generation (public) ─────────────────────────────────
    path('generate-qr', views.generate_qr_page, name='generate_qr'),

    # ── Worker Portal ──────────────────────────────────────────
    path('worker/login', views.worker_login, name='worker_login'),
    path('worker/logout', views.worker_logout, name='worker_logout'),
    path('worker/profile-setup', views.worker_profile_setup, name='worker_profile_setup'),
    path('worker/dashboard', views.worker_dashboard, name='worker_dashboard'),

    # ── Mobile/Android Worker APIs ──────────────────────────────
    path('api/worker/login', views.api_worker_login, name='api_worker_login'),
    path('api/worker/tasks', views.api_worker_tasks, name='api_worker_tasks'),
    path('api/task/accept', views.api_task_accept, name='api_task_accept'),
    path('api/task/resolve', views.api_task_resolve, name='api_task_resolve'),

    # ── Admin Portal ───────────────────────────────────────────
    path('admin-portal/login', admin_views.admin_login, name='admin_portal_login'),
    path('admin-portal/logout', admin_views.admin_logout, name='admin_portal_logout'),
    path('admin-portal/', admin_views.admin_dashboard, name='admin_dashboard'),
    path('admin-portal/workers', admin_views.admin_workers, name='admin_workers'),
    path('admin-portal/workers/add', admin_views.admin_add_worker, name='admin_add_worker'),
    path('admin-portal/workers/delete/<int:worker_id>', admin_views.admin_delete_worker, name='admin_delete_worker'),
    path('admin-portal/qr', admin_views.admin_qr_management, name='admin_qr_management'),
    path('admin-portal/qr/add-flat', admin_views.admin_add_flat, name='admin_add_flat'),
    path('admin-portal/qr/generate/<str:flat_number>', admin_views.admin_generate_qr, name='admin_generate_qr'),
    path('admin-portal/qr/delete/<str:flat_number>', admin_views.admin_delete_flat, name='admin_delete_flat'),
    path('admin-portal/complaints', admin_views.admin_complaints, name='admin_complaints'),
    path('admin-portal/complaints/<str:ref_id>', admin_views.admin_complaint_detail, name='admin_complaint_detail'),
    path('admin-portal/analytics', admin_views.admin_analytics, name='admin_analytics'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT if hasattr(settings, 'STATIC_ROOT') else None)
