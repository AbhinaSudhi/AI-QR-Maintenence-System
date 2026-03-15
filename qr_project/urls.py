from django.contrib import admin
from django.urls import path
from api import views
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render

def serve_report(request):
    return render(request, 'report.html')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('report', serve_report, name='report'),
    path('api/report', views.submit_report, name='submit_report'),
    path('api/status/<str:ref_id>', views.check_status, name='check_status'),
    path('api/qr/generate', views.generate_qr, name='generate_qr'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
