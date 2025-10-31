# models.py
from django.contrib.auth.models import AbstractUser
from django.db import models
import os

class CustomUser(AbstractUser):
    face_encoding = models.TextField(blank=True, null=True)  # Store face encoding as JSON
    face_image = models.ImageField(upload_to='face_images/', blank=True, null=True)
    is_face_registered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
class LoginAttempt(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    login_time = models.DateTimeField(auto_now_add=True)
    login_method = models.CharField(max_length=20, choices=[
        ('password', 'Password'),
        ('face', 'Face Recognition'),
        ('hybrid', 'Password + Face')
    ])
    success = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()