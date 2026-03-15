from django.db import models
import uuid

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
    category = models.CharField(max_length=100, default='Auto-detected')
    ai_category = models.CharField(max_length=100, null=True, blank=True)
    urgency = models.CharField(max_length=10, choices=URGENCY_CHOICES)
    description = models.TextField(blank=True)
    photo = models.ImageField(upload_to='complaints/', null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.reference_id:
            self.reference_id = uuid.uuid4().hex[:8].upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_id} - {self.flat_id}"
