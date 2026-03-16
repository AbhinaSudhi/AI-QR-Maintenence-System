from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.utils import timezone
from .models import WorkerProfile, Complaint, FlatQR
import qrcode
import os
from io import BytesIO
from django.core.files.base import ContentFile

# ─────────────────────────────────────────────
# ADMIN SESSION HELPERS
# ─────────────────────────────────────────────

ADMIN_USERNAME = 'ADMIN_FIXIT'
ADMIN_PASSWORD = 'admin_fixit'


def admin_required(view_func):
    """Decorator: redirect to admin login if not admin session."""
    def wrapper(request, *args, **kwargs):
        if not request.session.get('is_admin'):
            return redirect('admin_portal_login')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper


# ─────────────────────────────────────────────
# ADMIN AUTH
# ─────────────────────────────────────────────

def admin_login(request):
    if request.session.get('is_admin'):
        return redirect('admin_dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            request.session['is_admin'] = True
            return redirect('admin_dashboard')
        else:
            messages.error(request, 'Invalid admin credentials.')

    return render(request, 'admin_portal/login.html')


def admin_logout(request):
    request.session.flush()
    return redirect('admin_portal_login')


# ─────────────────────────────────────────────
# ADMIN DASHBOARD
# ─────────────────────────────────────────────

@admin_required
def admin_dashboard(request):
    total_complaints = Complaint.objects.count()
    pending = Complaint.objects.filter(status='Pending').count()
    in_progress = Complaint.objects.filter(status='In Progress').count()
    resolved = Complaint.objects.filter(status='Resolved').count()
    worker_count = WorkerProfile.objects.count()
    flat_count = FlatQR.objects.count()
    recent_complaints = Complaint.objects.order_by('-created_at')[:5]

    context = {
        'total_complaints': total_complaints,
        'pending': pending,
        'in_progress': in_progress,
        'resolved': resolved,
        'worker_count': worker_count,
        'flat_count': flat_count,
        'recent_complaints': recent_complaints,
    }
    return render(request, 'admin_portal/dashboard.html', context)


# ─────────────────────────────────────────────
# ADMIN WORKER MANAGEMENT
# ─────────────────────────────────────────────

@admin_required
def admin_workers(request):
    workers = WorkerProfile.objects.select_related('user').all()
    return render(request, 'admin_portal/workers.html', {'workers': workers})


@admin_required
def admin_add_worker(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        specialization = request.POST.get('specialization', 'plumber')
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        if not all([full_name, username, password]):
            messages.error(request, 'All fields are required.')
            return render(request, 'admin_portal/add_worker.html')

        if User.objects.filter(username=username).exists():
            messages.error(request, f'Username "{username}" already exists.')
            return render(request, 'admin_portal/add_worker.html')

        user = User.objects.create_user(username=username, password=password)
        WorkerProfile.objects.create(
            user=user,
            full_name=full_name,
            specialization=specialization,
            is_first_login=True,
        )
        messages.success(request, f'Worker "{full_name}" created successfully.')
        return redirect('admin_workers')

    return render(request, 'admin_portal/add_worker.html')


@admin_required
def admin_delete_worker(request, worker_id):
    worker = get_object_or_404(WorkerProfile, id=worker_id)
    if request.method == 'POST':
        name = worker.display_name()
        worker.user.delete()
        messages.success(request, f'Worker "{name}" deleted.')
    return redirect('admin_workers')


# ─────────────────────────────────────────────
# ADMIN QR MANAGEMENT
# ─────────────────────────────────────────────

@admin_required
def admin_qr_management(request):
    flats = FlatQR.objects.all()
    return render(request, 'admin_portal/qr_management.html', {'flats': flats})


@admin_required
def admin_add_flat(request):
    if request.method == 'POST':
        flat_number = request.POST.get('flat_number', '').strip().upper()
        if flat_number:
            FlatQR.objects.get_or_create(flat_number=flat_number)
            messages.success(request, f'Flat {flat_number} added.')
        return redirect('admin_qr_management')


@admin_required
def admin_generate_qr(request, flat_number):
    flat_obj = get_object_or_404(FlatQR, flat_number=flat_number)

    # Get base URL (try ngrok first)
    import urllib.request, json as _json, urllib.parse
    base_url = None
    try:
        req = urllib.request.Request('http://127.0.0.1:4040/api/tunnels')
        with urllib.request.urlopen(req, timeout=1) as response:
            data = _json.loads(response.read().decode())
            if data.get('tunnels'):
                base_url = data['tunnels'][0]['public_url']
    except Exception:
        pass

    if not base_url:
        host = request.META.get('HTTP_X_FORWARDED_HOST') or request.META.get('HTTP_HOST')
        protocol = request.META.get('HTTP_X_FORWARDED_PROTO') or request.scheme
        base_url = f"{protocol}://{host}"

    target_url = f"{base_url}/report?flat={urllib.parse.quote(flat_number)}"

    # Generate QR
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(target_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    buffer = BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)

    filename = f"{flat_number}_qr.png"
    flat_obj.qr_file.save(filename, ContentFile(buffer.read()), save=False)
    flat_obj.qr_status = 'Generated'
    flat_obj.save()

    messages.success(request, f'QR code generated for flat {flat_number}.')
    return redirect('admin_qr_management')


@admin_required
def admin_delete_flat(request, flat_number):
    flat_obj = get_object_or_404(FlatQR, flat_number=flat_number)
    if request.method == 'POST':
        flat_obj.delete()
        messages.success(request, f'Flat {flat_number} removed.')
    return redirect('admin_qr_management')


# ─────────────────────────────────────────────
# ADMIN COMPLAINT HISTORY
# ─────────────────────────────────────────────

@admin_required
def admin_complaints(request):
    query = request.GET.get('search', '').strip().upper()
    complaints = Complaint.objects.select_related('worker_profile__user').order_by('-created_at')

    if query:
        complaints = complaints.filter(reference_id__icontains=query)

    return render(request, 'admin_portal/complaints.html', {
        'complaints': complaints,
        'query': query,
    })


@admin_required
def admin_complaint_detail(request, ref_id):
    complaint = get_object_or_404(Complaint, reference_id=ref_id)
    return render(request, 'admin_portal/complaint_detail.html', {'complaint': complaint})


# ─────────────────────────────────────────────
# ADMIN ANALYTICS
# ─────────────────────────────────────────────

@admin_required
def admin_analytics(request):
    # Worker performance: resolved complaints per worker
    worker_performance = (
        WorkerProfile.objects
        .annotate(resolved_count=Count(
            'assigned_complaints',
            filter=Q(assigned_complaints__status='Resolved')
        ))
        .order_by('-resolved_count')
    )

    # Flat issue frequency
    flat_stats = (
        Complaint.objects
        .values('flat_id')
        .annotate(total=Count('id'))
        .order_by('-total')[:20]
    )

    # Category breakdown
    electrical_count = Complaint.objects.filter(issue_category__icontains='electrical').count()
    plumbing_count = Complaint.objects.filter(issue_category__icontains='plumbing').count()

    context = {
        'worker_performance': worker_performance,
        'flat_stats': flat_stats,
        'electrical_count': electrical_count,
        'plumbing_count': plumbing_count,
    }
    return render(request, 'admin_portal/analytics.html', context)
