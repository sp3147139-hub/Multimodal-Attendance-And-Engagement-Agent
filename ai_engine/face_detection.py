import cv2
import numpy as np

class FaceDetector:
    """
    Robust Face Detector using OpenCV.
    Provides multi-face detection, bounding box extraction, and approximate facial landmarks
    (eyes, nose, mouth center) for head pose estimation.
    """
    def __init__(self, min_confidence=0.5):
        self.min_confidence = min_confidence
        
        # Load Haar cascades provided natively with opencv-python
        cascade_dir = cv2.data.haarcascades
        self.face_cascade = cv2.CascadeClassifier(cascade_dir + "haarcascade_frontalface_default.xml")
        self.eye_cascade = cv2.CascadeClassifier(cascade_dir + "haarcascade_eye.xml")
        
        # Check if cascade loaded
        if self.face_cascade.empty():
            print("[!] Warning: Haar cascade frontalface failed to load.")
            
    def detect_faces(self, frame):
        """
        Detects faces in an RGB/BGR frame.
        Returns a list of dicts:
        [
            {
                'box': (x, y, w, h),
                'confidence': float,
                'center': (cx, cy),
                'landmarks': {'eyes': [(ex1, ey1), (ex2, ey2)], 'nose_approx': (nx, ny)}
            }
        ]
        """
        if frame is None or frame.size == 0:
            return []

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        # Equalize histogram for illumination invariant detection
        gray = cv2.equalizeHist(gray)
        
        # Multi-scale face detection
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.15,
            minNeighbors=5,
            minSize=(30, 30),
            flags=cv2.CASCADE_SCALE_IMAGE
        )
        
        results = []
        for (x, y, w, h) in faces:
            roi_gray = gray[y:y+h, x:x+w]
            
            # Detect eyes within upper half of face ROI for gaze/head-orientation cues
            upper_roi = roi_gray[0:int(h * 0.65), :]
            eyes = self.eye_cascade.detectMultiScale(upper_roi, scaleFactor=1.1, minNeighbors=3, minSize=(10, 10))
            
            eye_centers = []
            for (ex, ey, ew, eh) in eyes[:2]:
                eye_centers.append((x + ex + ew // 2, y + ey + eh // 2))
                
            # If two eyes detected, sort by x coordinate (left to right)
            if len(eye_centers) == 2:
                eye_centers.sort(key=lambda p: p[0])
                
            cx = x + w // 2
            cy = y + h // 2
            
            # Approximate nose tip location (geometrically ~0.55 down face center)
            nose_approx = (cx, int(y + h * 0.55))
            
            # Approximate confidence based on detection properties & eye presence
            conf = 0.85 if len(eye_centers) >= 1 else 0.70
            
            results.append({
                "box": (int(x), int(y), int(w), int(h)),
                "confidence": float(conf),
                "center": (int(cx), int(cy)),
                "landmarks": {
                    "eyes": eye_centers,
                    "nose_approx": nose_approx
                }
            })
            
        return results

    def extract_face_chip(self, frame, box, target_size=(100, 100)):
        """Extracts and normalizes a face chip for feature matching or thumbnail storage."""
        x, y, w, h = box
        h_frame, w_frame = frame.shape[:2]
        x1 = max(0, x)
        y1 = max(0, y)
        x2 = min(w_frame, x + w)
        y2 = min(h_frame, y + h)
        
        if x2 <= x1 or y2 <= y1:
            return None
            
        chip = frame[y1:y2, x1:x2]
        if chip.size == 0:
            return None
            
        return cv2.resize(chip, target_size)
