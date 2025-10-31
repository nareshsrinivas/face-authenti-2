# utils.py
import cv2
import numpy as np
from deepface import DeepFace
import json
import base64
from PIL import Image
import io
from django.conf import settings
import logging

class FaceRecognitionHandler:
    def __init__(self):
        self.model_name = 'Facenet512'  # High accuracy model
        self.detector_backend = 'opencv'
        self.distance_metric = 'cosine'
        self.threshold = 0.4  # Adjust based on testing
        
    def detect_faces(self, image_path):
        """Detect and count faces in image"""
        try:
            faces = DeepFace.extract_faces(
                img_path=image_path,
                detector_backend=self.detector_backend,
                enforce_detection=False
            )
            return len(faces), faces
        except Exception as e:
            logging.error(f"Face detection error: {str(e)}")
            return 0, []
    
    def generate_face_encoding(self, image_path):
        """Generate face encoding for storage"""
        try:
            face_count, faces = self.detect_faces(image_path)
            
            if face_count == 0:
                return None, "No face detected in the image"
            elif face_count > 1:
                return None, "Multiple faces detected. Please use an image with only one face"
            
            embedding = DeepFace.represent(
                img_path=image_path,
                model_name=self.model_name,
                detector_backend=self.detector_backend
            )
            
            return embedding[0]['embedding'], "Success"
        except Exception as e:
            return None, f"Error processing face: {str(e)}"
    
    def verify_face(self, live_image_path, stored_encoding):
        """Verify live image against stored encoding"""
        try:
            face_count, _ = self.detect_faces(live_image_path)
            
            if face_count == 0:
                return False, "No face detected"
            elif face_count > 1:
                return False, "Authentication failed: only one face can be used for login"
            
            live_embedding = DeepFace.represent(
                img_path=live_image_path,
                model_name=self.model_name,
                detector_backend=self.detector_backend
            )
            
            # Calculate distance between embeddings
            distance = DeepFace.dst.findCosineDistance(
                stored_encoding, 
                live_embedding[0]['embedding']
            )
            
            is_match = distance <= self.threshold
            confidence = (1 - distance) * 100
            
            return is_match, f"Match confidence: {confidence:.2f}%"
        except Exception as e:
            return False, f"Verification error: {str(e)}"