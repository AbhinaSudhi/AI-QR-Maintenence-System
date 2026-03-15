from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponse, JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Complaint
import qrcode
import base64
from io import BytesIO
import os
from .ai_classifier import predict_issue
from .notifications import send_worker_notification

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
            urgency=data.get('urgency'),
            description=data.get('description', ''),
            photo=photo
        )

        # Run AI prediction if photo exists
        if complaint.photo and complaint.photo.path and os.path.exists(complaint.photo.path):
            prediction = predict_issue(complaint.photo.path)
            complaint.issue_category = prediction.get('category', 'unknown')
            complaint.ai_confidence = prediction.get('confidence', 0.0)
            complaint.save()

        # Trigger Firebase Notification
        try:
            send_worker_notification(complaint, required_specialization=complaint.issue_category)
        except Exception as e:
            print("Failed to send notification:", e)

        return Response({
            'success': True, 
            'referenceId': complaint.reference_id,
            'issue_category': complaint.issue_category
        })
    except Exception as e:
        print("Error submitting report:", e)
        return Response({'success': False, 'error': 'Internal Server Error'}, status=500)

@api_view(['GET'])
def check_status(request, ref_id):
    complaint = get_object_or_404(Complaint, reference_id=ref_id)
    data = {
        'referenceId': complaint.reference_id,
        'flatId': complaint.flat_id,
        'status': complaint.status,
        'category': complaint.category,
        'aiCategory': complaint.ai_category,
        'createdAt': complaint.created_at.isoformat(),
        'workerName': complaint.worker_name,
        'workerPhone': complaint.worker_phone,
        'workerArrivalTime': complaint.worker_arrival_time.isoformat() if complaint.worker_arrival_time else None,
    }
    return Response({'success': True, 'complaint': data})

def serve_status(request):
    return render(request, 'status.html')

def generate_qr(request):
    flat = request.GET.get('flat', '')
    block = request.GET.get('block', '')
    floor = request.GET.get('floor', '')
    
    # Dynamically get host like in Node.js
    import urllib.request, json
    base_url = None
    try:
        req = urllib.request.Request('http://127.0.0.1:4040/api/tunnels')
        with urllib.request.urlopen(req, timeout=1) as response:
            data = json.loads(response.read().decode())
            if data.get('tunnels'):
                base_url = data['tunnels'][0]['public_url']
    except Exception as e:
        print("Could not fetch ngrok url:", e)

    if not base_url:
        host = request.META.get('HTTP_X_FORWARDED_HOST') or request.META.get('HTTP_HOST')
        protocol = request.META.get('HTTP_X_FORWARDED_PROTO') or request.scheme
        base_url = f"{protocol}://{host}"
    
    import urllib.parse
    params = urllib.parse.urlencode({
        'flat': flat,
        'block': block,
        'floor': floor
    })
    target_url = f"{base_url}/report?{params}"

    qr = qrcode.QRCode(version=1, box_size=10, border=3)
    qr.add_data(target_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    img_str = base64.b64encode(buffer.getvalue()).decode("utf-8")
    qr_data_url = f"data:image/png;base64,{img_str}"

    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>QR Code for {flat or 'Report'}</title>
        <style>
            body {{
                margin: 0;
                padding: 0;
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
                background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            }}
            .card {{
                background: white;
                padding: 2.5rem;
                border-radius: 16px;
                box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
                text-align: center;
                max-width: 400px;
                width: 90%;
                transition: transform 0.3s ease;
            }}
            .card:hover {{ transform: translateY(-5px); }}
            .title {{ color: #2c3e50; font-size: 1.5rem; margin: 0 0 0.5rem 0; font-weight: 600; }}
            .subtitle {{ color: #7f8c8d; margin: 0 0 2rem 0; font-size: 0.95rem; }}
            .qr-container {{
                background: white; padding: 1rem; border-radius: 12px;
                border: 2px dashed #e2e8f0; margin-bottom: 2rem; display: inline-block;
            }}
            .qr-image {{ max-width: 100%; height: auto; display: block; }}
            .btn {{
                display: inline-block; background: #3498db; color: white;
                text-decoration: none; padding: 0.8rem 1.5rem; border-radius: 8px;
                font-weight: 500; transition: all 0.2s ease;
                box-shadow: 0 4px 6px rgba(52, 152, 219, 0.2);
            }}
            .btn:hover {{ background: #2980b9; transform: translateY(-2px); }}
        </style>
    </head>
    <body>
        <div class="card">
            <h1 class="title">Maintenance Report QR</h1>
            <p class="subtitle">Unit: {flat or 'N/A'} | Block: {block or 'N/A'} | Floor: {floor or 'N/A'}</p>
            <div class="qr-container">
                <img src="{qr_data_url}" alt="QR Code" class="qr-image" />
            </div>
            <div>
                <a href="{qr_data_url}" download="qr-flat-{flat or 'unknown'}.png" class="btn">
                    Download QR Code
                </a>
            </div>
        </div>
    </body>
    </html>
    """
    return HttpResponse(html)

# ==========================================
# WORKER PORTAL VIEWS
# ==========================================

from .models import WorkerProfile
from django.utils import timezone
import datetime

def worker_register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        phone = request.POST.get('phone', '')
        specialization = request.POST.get('specialization', 'General')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'worker_register.html')
        
        user = User.objects.create_user(username=username, password=password)
        WorkerProfile.objects.create(user=user, phone_number=phone, specialization=specialization)
        
        # Log them in immediately after register
        login(request, user)
        return redirect('worker_dashboard')
        
    return render(request, 'worker_register.html')

def worker_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('worker_dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
            
    return render(request, 'worker_login.html')

def worker_logout(request):
    logout(request)
    return redirect('worker_login')

@login_required(login_url='worker_login')
def worker_dashboard(request):
    worker = getattr(request.user, 'worker_profile', None)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        complaint_id = request.POST.get('complaint_id')
        complaint = get_object_or_404(Complaint, id=complaint_id)
        
        if action == 'assign':
            complaint.status = 'In Progress'
            complaint.worker_profile = worker
            complaint.worker_name = request.user.username
            complaint.worker_phone = worker.phone_number if worker else ''
            complaint.worker_arrival_time = timezone.now() + datetime.timedelta(hours=1)
            complaint.save()
            messages.success(request, f"Complaint {complaint.reference_id} assigned to you.")
        
        elif action == 'resolve':
            complaint.status = 'Resolved'
            complaint.save()
            messages.success(request, f"Complaint {complaint.reference_id} marked as resolved.")
            
        return redirect('worker_dashboard')

    if worker:
        my_complaints = Complaint.objects.filter(worker_profile=worker).exclude(status='Resolved').order_by('-created_at')
        available_complaints = Complaint.objects.filter(worker_profile__isnull=True, status='Pending').order_by('-created_at')
    else:
        my_complaints = None
        available_complaints = Complaint.objects.filter(status='Pending').order_by('-created_at')
        
    context = {
        'my_complaints': my_complaints,
        'available_complaints': available_complaints,
        'worker': worker
    }
    return render(request, 'worker_dashboard.html', context)

# ==========================================
# ANDROID WORKER API ENDPOINTS (JSON)
# ==========================================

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
                'specialization': worker.specialization if worker else 'none'
            }
        })
    return Response({'success': False, 'error': 'Invalid credentials'}, status=401)

@api_view(['GET'])
def api_worker_tasks(request):
    # For now, return tasks based on specialization or general
    # In a real app, we'd use token auth. For this prototype, we'll allow filtering by spec in params
    specialization = request.query_params.get('specialization', 'plumber')
    
    # Map 'plumber' to 'plumbing' stored in issue_category if needed, 
    # but we should probably just return tasks where specialization matches
    tasks = Complaint.objects.filter(status='Pending').order_by('-created_at')
    
    # If the app sends specialization, we can filter
    # if specialization:
    #     tasks = tasks.filter(issue_category__icontains=specialization)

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
            'photoUrl': request.build_absolute_uri(t.photo.url) if t.photo else None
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
    complaint.worker_name = user.username
    complaint.worker_phone = worker.phone_number if worker else ''
    complaint.worker_arrival_time = timezone.now() + datetime.timedelta(hours=1)
    complaint.save()
    
    return Response({'success': True, 'message': 'Task accepted'})

@api_view(['POST'])
def api_task_resolve(request):
    complaint_id = request.data.get('complaint_id')
    complaint = get_object_or_404(Complaint, id=complaint_id)
    
    complaint.status = 'Resolved'
    complaint.save()
    
    return Response({'success': True, 'message': 'Task resolved'})
