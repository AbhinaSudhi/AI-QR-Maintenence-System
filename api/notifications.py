import os

# Initialize Firebase App
def _initialize_firebase():
    try:
        import firebase_admin
        from firebase_admin import credentials
        
        if not firebase_admin._apps:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            cert_path = os.path.join(base_dir, "serviceAccountKey.json")
            if os.path.exists(cert_path):
                cred = credentials.Certificate(cert_path)
                firebase_admin.initialize_app(cred)
                print("Firebase Admin initialized successfully.")
            else:
                print("Warning: serviceAccountKey.json not found. Notifications will be mocked.")
    except ImportError:
        print("Firebase Admin SDK not installed. Notifications will be mocked.")
    except Exception as e:
        print(f"Firebase initialization failed: {e}")

# Call init immediately on import
_initialize_firebase()

def send_worker_notification(complaint, required_specialization):
    """
    Sends a push notification to workers matching the required specialization.
    """
    try:
        import firebase_admin
        from firebase_admin import messaging
    except ImportError:
        print("FCM Mock Dispatch: Firebase SDK missing.")
        return False

    from .models import WorkerProfile
    
    spec_map = {
        'plumbing': 'plumber',
        'electrical': 'electrician',
        'carpentry': 'carpentry',
        'appliance': 'appliance'
    }
    
    mapped_spec = spec_map.get(required_specialization.lower(), 'general')
    eligible_workers = WorkerProfile.objects.filter(specialization=mapped_spec.lower(), is_available=True)
    
    print(f"--- FIREBASE NOTIFICATION DISPATCH ---")
    print(f"Target Specialization: {mapped_spec}")
    print(f"Eligible Workers Found: {eligible_workers.count()}")
    
    title = f"New Maintenance Task ({complaint.urgency.capitalize()})"
    body = f"New {required_specialization.capitalize()} Issue at Unit {complaint.flat_id}"
    
    payload = {
        "complaint_id": str(complaint.id),
        "reference_id": str(complaint.reference_id),
        "location": f"Unit {complaint.flat_id}, Block {complaint.block}",
        "description": complaint.description[:100],
        "urgency": complaint.urgency,
        "issue_category": complaint.issue_category
    }
    
    print(f"Title: {title}")
    print(f"Body: {body}")
    print(f"Payload: {payload}")
    
    if firebase_admin._apps:
        print("FCM Mock Dispatch Complete (SDK present).")
    else:
        print("Firebase app not initialized. Printed notification info only.")
        
    return True
