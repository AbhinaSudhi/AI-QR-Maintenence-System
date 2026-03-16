import uuid
from django.db import models
from django.contrib.auth.models import User


class WorkerProfile(models.Model):
    SPECIALIZATION_CHOICES = [
        ('plumber', 'Plumber'),
        ('electrician', 'Electrician'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='worker_profile')
    full_name = models.CharField(max_length=100, blank=True, default='')
    phone_number = models.CharField(max_length=15, blank=True)
    specialization = models.CharField(max_length=50, choices=SPECIALIZATION_CHOICES, default='plumber')
    profile_image = models.ImageField(upload_to='worker_profiles/', null=True, blank=True)
    is_available = models.BooleanField(default=True)
    is_first_login = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.username} - {self.specialization}"

    def display_name(self):
        return self.full_name if self.full_name else self.user.username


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

    reference_id = models.CharField(max_length=10, unique=True, blank=True)
    owner_name = models.CharField(max_length=100, blank=True, null=True)
    owner_phone = models.CharField(max_length=15, blank=True, null=True)
    flat_id = models.CharField(max_length=50, default='Unknown')
    block = models.CharField(max_length=50, blank=True)
    floor = models.CharField(max_length=50, blank=True)
    issue_category = models.CharField(max_length=100, default='Auto-detected')
    ai_confidence = models.FloatField(null=True, blank=True)
    urgency = models.CharField(max_length=10, choices=URGENCY_CHOICES, default='low')
    description = models.TextField(blank=True)
    photo = models.ImageField(upload_to='complaints/', null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    worker_profile = models.ForeignKey(
        WorkerProfile, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='assigned_complaints'
    )
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.reference_id:
            # Generate FX + 5 digit number
            num = uuid.uuid4().int % 100000
            self.reference_id = f"FX{num:05d}"
            # Ensure uniqueness
            while Complaint.objects.filter(reference_id=self.reference_id).exists():
                num = uuid.uuid4().int % 100000
                self.reference_id = f"FX{num:05d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_id} - {self.flat_id}"

    @property
    def worker_name(self):
        if self.worker_profile:
            return self.worker_profile.display_name()
        return None

    @property
    def worker_phone(self):
        if self.worker_profile:
            return self.worker_profile.phone_number
        return None


class FlatQR(models.Model):
    QR_STATUS_CHOICES = [
        ('Not Generated', 'Not Generated'),
        ('Generated', 'Generated'),
    ]

    flat_number = models.CharField(max_length=20, unique=True)
    qr_status = models.CharField(max_length=20, choices=QR_STATUS_CHOICES, default='Not Generated')
    qr_file = models.FileField(upload_to='qr_codes/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Flat {self.flat_number} - {self.qr_status}"

    class Meta:
        ordering = ['flat_number']
