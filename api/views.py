from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404, render
from django.http import HttpResponse, JsonResponse
from .models import Complaint
import qrcode
import base64
from io import BytesIO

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
            category=data.get('category', 'Auto-detected'),
            urgency=data.get('urgency'),
            description=data.get('description', ''),
            photo=photo
        )

        return Response({'success': True, 'referenceId': complaint.reference_id})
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
        'createdAt': complaint.created_at.isoformat()
    }
    return Response({'success': True, 'complaint': data})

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
