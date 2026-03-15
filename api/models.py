import uuid
from django.db import models
from django.contrib.auth.models import User

class WorkerProfile(models.Model):
    SPECIALIZATION_CHOICES = [
        ('plumber', 'Plumber'),
        ('electrician', 'Electrician'),
        ('carpentry', 'Carpentry'),
        ('appliance', 'Appliance'),
        ('general', 'General'),
        ('other', 'Other'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='worker_profile')
    phone_number = models.CharField(max_length=15, blank=True)
    specialization = models.CharField(max_length=50, choices=SPECIALIZATION_CHOICES, default='General')
    is_available = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.username} - {self.specialization}"

class Complaint(models.Model):
    URGENCY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ]

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('In Progress', 'In Progress'),
        ('Resolved', 'Resolved'),
    ]

    reference_id = models.CharField(max_length=8, unique=True, blank=True)
    owner_name = models.CharField(max_length=100, blank=True, null=True)
    owner_phone = models.CharField(max_length=15, blank=True, null=True)
    flat_id = models.CharField(max_length=50, default='Unknown')
    block = models.CharField(max_length=50, blank=True)
    floor = models.CharField(max_length=50, blank=True)
    issue_category = models.CharField(max_length=100, default='Auto-detected')
    ai_confidence = models.FloatField(null=True, blank=True)
    urgency = models.CharField(max_length=10, choices=URGENCY_CHOICES)
    description = models.TextField(blank=True)
    photo = models.ImageField(upload_to='complaints/', null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    worker_name = models.CharField(max_length=100, blank=True, null=True)
    worker_phone = models.CharField(max_length=15, blank=True, null=True)
    worker_arrival_time = models.DateTimeField(blank=True, null=True)
    worker_profile = models.ForeignKey(WorkerProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_complaints')
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.reference_id:
            self.reference_id = uuid.uuid4().hex[:8].upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_id} - {self.flat_id}"
