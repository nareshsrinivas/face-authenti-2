# views.py
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.views.decorators.csrf import csrf_protect
from django.utils.decorators import method_decorator
from django.views import View
from django.utils import timezone
import pytz
import json
import os

class FaceRegistrationView(View):
    @method_decorator(csrf_protect)
    def post(self, request):
        form = FaceRegistrationForm(request.POST, request.FILES)
        
        if form.is_valid():
            user = form.save(commit=False)
            
            # Process face image
            face_handler = FaceRecognitionHandler()
            face_image = request.FILES['face_image']
            
            # Save temporary image
            temp_path = f"temp_{user.username}_{timezone.now().timestamp()}.jpg"
            with open(temp_path, 'wb') as f:
                for chunk in face_image.chunks():
                    f.write(chunk)
            
            # Generate face encoding
            encoding, message = face_handler.generate_face_encoding(temp_path)
            
            if encoding:
                user.face_encoding = json.dumps(encoding)
                user.is_face_registered = True
                user.save()
                
                # Clean up temp file
                os.remove(temp_path)
                
                messages.success(request, "Registration successful! You can now login using face recognition.")
                return redirect('login')
            else:
                os.remove(temp_path)
                messages.error(request, f"Face registration failed: {message}")
        
        return render(request, 'registration/register.html', {'form': form})

class FaceLoginView(View):
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    @method_decorator(csrf_protect)
    def post(self, request):
        form = FaceLoginForm(request.POST, request.FILES)
        
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            login_method = form.cleaned_data['login_method']
            face_image = form.cleaned_data.get('face_image')
            
            user = None
            success = False
            
            if login_method == 'password':
                user = authenticate(username=username, password=password)
                success = user is not None
                
            elif login_method == 'face':
                success, user = self.authenticate_with_face(face_image, username)
                
            elif login_method == 'hybrid':
                user = authenticate(username=username, password=password)
                if user:
                    face_success, _ = self.authenticate_with_face(face_image, username)
                    success = face_success
                else:
                    success = False
            
            # Log attempt
            ist = pytz.timezone('Asia/Kolkata')
            LoginAttempt.objects.create(
                user=user if user else CustomUser.objects.filter(username=username).first(),
                login_method=login_method,
                success=success,
                ip_address=self.get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            if success and user:
                login(request, user)
                login_time = timezone.now().astimezone(ist)
                messages.success(
                    request, 
                    f"Login successful! Welcome back, {user.username}. "
                    f"Login time: {login_time.strftime('%d/%m/%Y %I:%M %p IST')}"
                )
                return redirect('dashboard')
            else:
                messages.error(request, "Authentication failed. Please try again.")
        
        return render(request, 'registration/login.html', {'form': form})
    
    def authenticate_with_face(self, face_image, username=None):
        if not face_image:
            return False, None
        
        face_handler = FaceRecognitionHandler()
        
        # Save temporary image
        temp_path = f"temp_login_{timezone.now().timestamp()}.jpg"
        with open(temp_path, 'wb') as f:
            for chunk in face_image.chunks():
                f.write(chunk)
        
        try:
            if username:
                # Verify against specific user
                try:
                    user = CustomUser.objects.get(username=username, is_face_registered=True)
                    stored_encoding = json.loads(user.face_encoding)
                    is_match, message = face_handler.verify_face(temp_path, stored_encoding)
                    
                    if is_match:
                        return True, user
                    else:
                        messages.error(None, message)
                        return False, None
                except CustomUser.DoesNotExist:
                    return False, None
            else:
                # Check against all users with face registration
                users_with_faces = CustomUser.objects.filter(is_face_registered=True)
                
                for user in users_with_faces:
                    stored_encoding = json.loads(user.face_encoding)
                    is_match, message = face_handler.verify_face(temp_path, stored_encoding)
                    
                    if is_match:
                        return True, user
                
                return False, None
        finally:
            os.remove(temp_path)