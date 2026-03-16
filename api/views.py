from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponse, JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
import datetime
import qrcode
import base64
from io import BytesIO
import os
import urllib.request
import urllib.parse
import json as _json

from .models import Complaint, WorkerProfile
from .ai_classifier import predict_issue


# ─────────────────────────────────────────────────────────
# 1. USER COMPLAINT SUBMISSION
# ─────────────────────────────────────────────────────────

@api_view(['POST'])
def submit_report(request):
    try:
        data = request.data
        photo = request.FILES.get('photo')

        complaint = Complaint.objects.create(
            flat_id=data.get('flatId', 'Unknown'),
            block=data.get('block', ''),
            floor=data.get('floor', ''),
            owner_name=data.get('ownerName', ''),
            owner_phone=data.get('ownerPhone', ''),
            issue_category='Auto-detected',
            ai_confidence=0.0,
            urgency=data.get('urgency', 'low'),
            description=data.get('description', ''),
            photo=photo,
        )

        # Run AI prediction
        if complaint.photo and complaint.photo.path and os.path.exists(complaint.photo.path):
            prediction = predict_issue(complaint.photo.path)
            complaint.issue_category = prediction.get('category', 'unknown').upper()
            complaint.ai_confidence = prediction.get('confidence', 0.0)
            complaint.save()

        # Try Firebase notification
        try:
            from .notifications import send_worker_notification
            send_worker_notification(complaint, required_specialization=complaint.issue_category)
        except Exception as e:
            print("Notification failed:", e)

        return Response({
            'success': True,
            'referenceId': complaint.reference_id,
            'issue_category': complaint.issue_category,
            'confidence': round((complaint.ai_confidence or 0) * 100, 1),
        })
    except Exception as e:
        print("Error submitting report:", e)
        return Response({'success': False, 'error': 'Internal Server Error'}, status=500)


# ─────────────────────────────────────────────────────────
# 2. COMPLAINT STATUS / TRACKING APIs
# ─────────────────────────────────────────────────────────

@api_view(['GET'])
def check_status(request, ref_id):
    """Return full complaint detail. Worker contact only exposed after acceptance."""
    complaint = get_object_or_404(Complaint, reference_id=ref_id.upper())
    accepted = complaint.status in ('In Progress', 'Resolved')

    worker_name = None
    worker_phone = None
    if accepted and complaint.worker_profile:
        worker_name = complaint.worker_profile.display_name()
        worker_phone = complaint.worker_profile.phone_number

    photo_url = None
    if complaint.photo:
        try:
            photo_url = request.build_absolute_uri(complaint.photo.url)
        except Exception:
            pass

    data = {
        'referenceId': complaint.reference_id,
        'flatId': complaint.flat_id,
        'status': complaint.status,
        'category': complaint.issue_category,
        'urgency': complaint.urgency,
        'description': complaint.description,
        'photoUrl': photo_url,
        'createdAt': complaint.created_at.isoformat(),
        'acceptedAt': complaint.accepted_at.isoformat() if complaint.accepted_at else None,
        'resolvedAt': complaint.resolved_at.isoformat() if complaint.resolved_at else None,
        'workerName': worker_name,
        'workerPhone': worker_phone,
    }
    return Response({'success': True, 'complaint': data})


@api_view(['GET'])
def complaints_by_flat(request, flat_id):
    """Return all complaints for a flat (summary list for tracking page)."""
    complaints = Complaint.objects.filter(flat_id=flat_id).order_by('-created_at')
    data = []
    for c in complaints:
        data.append({
            'referenceId': c.reference_id,
            'category': c.issue_category,
            'status': c.status,
            'urgency': c.urgency,
            'createdAt': c.created_at.isoformat(),
        })
    return Response({'success': True, 'complaints': data, 'flat_id': flat_id})


# ─────────────────────────────────────────────────────────
# 3. PAGE SERVES
# ─────────────────────────────────────────────────────────

def serve_status(request):
    return render(request, 'status.html')


# ─────────────────────────────────────────────────────────
# 4. QR CODE GENERATION (admin-facing inline page)
# ─────────────────────────────────────────────────────────

def generate_qr_page(request):
    """Standalone QR preview page (for backward compat / direct URL access)."""
    flat = request.GET.get('flat', '')
    block = request.GET.get('block', '')
    floor = request.GET.get('floor', '')

    base_url = None
    try:
        req = urllib.request.Request('http://127.0.0.1:4040/api/tunnels')
        with urllib.request.urlopen(req, timeout=1) as response:
            td = _json.loads(response.read().decode())
            if td.get('tunnels'):
                base_url = td['tunnels'][0]['public_url']
    except Exception:
        pass

    if not base_url:
        host = request.META.get('HTTP_X_FORWARDED_HOST') or request.META.get('HTTP_HOST')
        protocol = request.META.get('HTTP_X_FORWARDED_PROTO') or request.scheme
        base_url = f"{protocol}://{host}"

    params = urllib.parse.urlencode({'flat': flat, 'block': block, 'floor': floor})
    target_url = f"{base_url}/report?{params}"

    qr = qrcode.QRCode(version=1, box_size=10, border=3)
    qr.add_data(target_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    buffer = BytesIO()
    img.save(buffer, format="PNG")
    img_str = base64.b64encode(buffer.getvalue()).decode("utf-8")
    qr_data_url = f"data:image/png;base64,{img_str}"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>QR Code - {flat or 'Report'}</title>
  <style>
    body {{ margin:0; padding:0; min-height:100vh; display:flex; align-items:center;
      justify-content:center; font-family:'Segoe UI',sans-serif;
      background: linear-gradient(135deg, #0d1117 0%, #1a2744 100%); }}
    .card {{ background:#161b22; padding:2.5rem; border-radius:16px;
      box-shadow:0 10px 30px rgba(0,0,0,0.5); text-align:center; max-width:400px;
      width:90%; border:1px solid #30363d; }}
    .title {{ color:#e6edf3; font-size:1.5rem; margin:0 0 .5rem; font-weight:600; }}
    .subtitle {{ color:#7d8590; margin:0 0 2rem; font-size:.95rem; }}
    .qr-container {{ background:#fff; padding:1rem; border-radius:12px; margin-bottom:2rem; display:inline-block; }}
    .qr-image {{ max-width:100%; height:auto; display:block; }}
    .btn {{ display:inline-block; background:#3b82f6; color:#fff; text-decoration:none;
      padding:.8rem 1.5rem; border-radius:8px; font-weight:500; }}
  </style>
</head>
<body>
  <div class="card">
    <h1 class="title">🔧 FixIt QR Code</h1>
    <p class="subtitle">Flat: <strong style="color:#fff">{flat or 'N/A'}</strong></p>
    <div class="qr-container">
      <img src="{qr_data_url}" alt="QR Code" class="qr-image" />
    </div>
    <div>
      <a href="{qr_data_url}" download="qr-flat-{flat or 'unknown'}.png" class="btn">⬇ Download QR</a>
    </div>
  </div>
</body>
</html>"""
    return HttpResponse(html)


# ─────────────────────────────────────────────────────────
# 5. WORKER PORTAL (Web)
# ─────────────────────────────────────────────────────────

def worker_login(request):
    if request.user.is_authenticated:
        return redirect('worker_dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        user = authenticate(request, username=username, password=password)

        if user is not None:
            # Check user has a WorkerProfile
            if not hasattr(user, 'worker_profile'):
                messages.error(request, 'This account is not a worker account.')
                return render(request, 'worker_login.html')

            login(request, user)
            if user.worker_profile.is_first_login:
                return redirect('worker_profile_setup')
            return redirect('worker_dashboard')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'worker_login.html')


def worker_logout(request):
    logout(request)
    return redirect('worker_login')


@login_required(login_url='worker_login')
def worker_profile_setup(request):
    worker = getattr(request.user, 'worker_profile', None)
    if not worker:
        return redirect('worker_login')

    if not worker.is_first_login:
        return redirect('worker_dashboard')

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        profile_image = request.FILES.get('profile_image')

        if not full_name or not phone:
            messages.error(request, 'Name and phone number are required.')
            return render(request, 'worker_profile_setup.html', {'worker': worker})

        worker.full_name = full_name
        worker.phone_number = phone
        if profile_image:
            worker.profile_image = profile_image
        worker.is_first_login = False
        worker.save()

        messages.success(request, f'Profile set up successfully! Welcome, {full_name}!')
        return redirect('worker_dashboard')

    return render(request, 'worker_profile_setup.html', {'worker': worker})


@login_required(login_url='worker_login')
def worker_dashboard(request):
    worker = getattr(request.user, 'worker_profile', None)

    if not worker:
        logout(request)
        return redirect('worker_login')

    # First-login guard
    if worker.is_first_login:
        return redirect('worker_profile_setup')

    if request.method == 'POST':
        action = request.POST.get('action')
        complaint_id = request.POST.get('complaint_id')
        complaint = get_object_or_404(Complaint, id=complaint_id)

        if action == 'accept':
            complaint.status = 'In Progress'
            complaint.worker_profile = worker
            complaint.accepted_at = timezone.now()
            complaint.save()
            messages.success(request, f'Job {complaint.reference_id} accepted!')

        elif action == 'in_progress':
            if complaint.worker_profile == worker:
                complaint.status = 'In Progress'
                complaint.save()
                messages.success(request, f'Complaint {complaint.reference_id} marked In Progress.')

        elif action == 'resolve':
            if complaint.worker_profile == worker:
                complaint.status = 'Resolved'
                complaint.resolved_at = timezone.now()
                complaint.save()
                messages.success(request, f'Complaint {complaint.reference_id} marked as Resolved.')

        return redirect('worker_dashboard')

    # My assigned (non-resolved) tasks
    my_complaints = Complaint.objects.filter(
        worker_profile=worker
    ).exclude(status='Resolved').order_by('-created_at')

    my_resolved = Complaint.objects.filter(
        worker_profile=worker, status='Resolved'
    ).order_by('-resolved_at')[:5]

    # Map specialization → category keyword
    spec_to_category = {
        'electrician': 'electrical',
        'plumber': 'plumbing',
    }
    category_keyword = spec_to_category.get(worker.specialization, '')

    # Available complaints: unassigned, matching specialization
    available_complaints = Complaint.objects.filter(
        worker_profile__isnull=True,
        status='Pending',
        issue_category__icontains=category_keyword,
    ).order_by('-created_at')

    context = {
        'worker': worker,
        'my_complaints': my_complaints,
        'my_resolved': my_resolved,
        'available_complaints': available_complaints,
    }
    return render(request, 'worker_dashboard.html', context)


# ─────────────────────────────────────────────────────────
# 6. ANDROID / MOBILE JSON APIs
# ─────────────────────────────────────────────────────────

@api_view(['POST'])
def api_worker_login(request):
    username = request.data.get('username')
    password = request.data.get('password')
    user = authenticate(request, username=username, password=password)

    if user:
        worker = getattr(user, 'worker_profile', None)
        return Response({
            'success': True,
            'user': {
                'id': user.id,
                'username': user.username,
                'full_name': worker.display_name() if worker else user.username,
                'specialization': worker.specialization if worker else 'none',
                'is_first_login': worker.is_first_login if worker else False,
            }
        })
    return Response({'success': False, 'error': 'Invalid credentials'}, status=401)


@api_view(['GET'])
def api_worker_tasks(request):
    specialization = request.query_params.get('specialization', '')
    worker_id = request.query_params.get('worker_id')

    tasks = Complaint.objects.filter(status='Pending').order_by('-created_at')

    if specialization:
        spec_map = {'electrician': 'electrical', 'plumber': 'plumbing'}
        kw = spec_map.get(specialization.lower(), specialization.lower())
        tasks = tasks.filter(issue_category__icontains=kw)

    task_list = []
    for t in tasks:
        task_list.append({
            'id': t.id,
            'referenceId': t.reference_id,
            'flatId': t.flat_id,
            'block': t.block,
            'description': t.description,
            'urgency': t.urgency,
            'category': t.issue_category,
            'status': t.status,
            'photoUrl': request.build_absolute_uri(t.photo.url) if t.photo else None,
            # Privacy: no owner info before accept
        })

    return Response({'success': True, 'tasks': task_list})


@api_view(['POST'])
def api_task_accept(request):
    complaint_id = request.data.get('complaint_id')
    worker_id = request.data.get('worker_id')

    complaint = get_object_or_404(Complaint, id=complaint_id)
    user = get_object_or_404(User, id=worker_id)
    worker = getattr(user, 'worker_profile', None)

    complaint.status = 'In Progress'
    complaint.worker_profile = worker
    complaint.accepted_at = timezone.now()
    complaint.save()

    # Now return owner info to worker
    return Response({
        'success': True,
        'message': 'Task accepted',
        'owner_name': complaint.owner_name,
        'owner_phone': complaint.owner_phone,
    })


@api_view(['POST'])
def api_task_resolve(request):
    complaint_id = request.data.get('complaint_id')
    complaint = get_object_or_404(Complaint, id=complaint_id)
    complaint.status = 'Resolved'
    complaint.resolved_at = timezone.now()
    complaint.save()
    return Response({'success': True, 'message': 'Task resolved'})
