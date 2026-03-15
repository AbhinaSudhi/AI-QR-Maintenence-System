from django.contrib import admin
from django.urls import path
from api import views
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, redirect

def serve_report(request):
    return render(request, 'report.html')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', lambda request: redirect('report')),
    path('report', serve_report, name='report'),
    path('status', views.serve_status, name='status'),
    path('api/report', views.submit_report, name='submit_report'),
    path('api/status/<str:ref_id>', views.check_status, name='check_status'),
    # Worker Portal
    path('worker/register', views.worker_register, name='worker_register'),
    path('worker/login', views.worker_login, name='worker_login'),
    path('worker/logout', views.worker_logout, name='worker_logout'),
    path('worker/dashboard', views.worker_dashboard, name='worker_dashboard'),
    # Android Worker API
    path('api/worker/login', views.api_worker_login, name='api_worker_login'),
    path('api/worker/tasks', views.api_worker_tasks, name='api_worker_tasks'),
    path('api/task/accept', views.api_task_accept, name='api_task_accept'),
    path('api/task/resolve', views.api_task_resolve, name='api_task_resolve'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
