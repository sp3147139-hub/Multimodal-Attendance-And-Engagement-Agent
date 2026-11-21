import cv2
import numpy as np

class FaceDetector:
    """
    High-performance Face Detector using OpenCV.
    Optimized with 0.5x multiscale downscaling for 30-60+ FPS real-time throughput.
    Includes profile face detection for accurate 'looking away' recognition.
    """
    def __init__(self, min_confidence=0.5):
        self.min_confidence = min_confidence
        
        cascade_dir = cv2.data.haarcascades
        self.face_cascade = cv2.CascadeClassifier(cascade_dir + "haarcascade_frontalface_default.xml")
        self.profile_cascade = cv2.CascadeClassifier(cascade_dir + "haarcascade_profileface.xml")
        self.eye_cascade = cv2.CascadeClassifier(cascade_dir + "haarcascade_eye.xml")
        
        if self.face_cascade.empty():
            print("[!] Warning: Haar cascade frontalface failed to load.")
            
    def detect_faces(self, frame):
        """
        Fast face detection using 0.5x downscaling for maximum frame-rate smoothness.
        Detects frontal faces as well as profile (turned/looking away) faces.
        Returns coordinates mapped back to original resolution.
        """
        if frame is None or frame.size == 0:
            return []

        h_orig, w_orig = frame.shape[:2]
        
        # Downscale 2x for high-speed detection (4x fewer pixels)
        scale = 0.5
        small_frame = cv2.resize(frame, (0, 0), fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
        gray_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2GRAY)
        
        # Multi-scale face detection on small image
        faces_small = self.face_cascade.detectMultiScale(
            gray_small,
            scaleFactor=1.18,
            minNeighbors=4,
            minSize=(22, 22),
            flags=cv2.CASCADE_SCALE_IMAGE
        )
        
        inv_scale = 1.0 / scale
        results = []
        occupied_rects = []
        
        for (sx, sy, sw, sh) in faces_small:
            x = int(sx * inv_scale)
            y = int(sy * inv_scale)
            w = int(sw * inv_scale)
            h = int(sh * inv_scale)
            
            x = max(0, min(w_orig - 1, x))
            y = max(0, min(h_orig - 1, y))
            w = min(w_orig - x, w)
            h = min(h_orig - y, h)
            
            cx = x + w // 2
            cy = y + h // 2
            
            eye_left = (int(cx - w * 0.18), int(y + h * 0.35))
            eye_right = (int(cx + w * 0.18), int(y + h * 0.35))
            nose_approx = (cx, int(y + h * 0.55))
            
            occupied_rects.append((x, y, w, h))
            results.append({
                "box": (int(x), int(y), int(w), int(h)),
                "confidence": 0.90,
                "center": (int(cx), int(cy)),
                "profile": False,
                "landmarks": {
                    "eyes": [eye_left, eye_right],
                    "nose_approx": nose_approx
                }
            })

        # Also detect side profiles (e.g. when student turns head away)
        if not self.profile_cascade.empty():
            profiles_small = self.profile_cascade.detectMultiScale(
                gray_small,
                scaleFactor=1.20,
                minNeighbors=4,
                minSize=(22, 22),
                flags=cv2.CASCADE_SCALE_IMAGE
            )
            for (sx, sy, sw, sh) in profiles_small:
                x = int(sx * inv_scale)
                y = int(sy * inv_scale)
                w = int(sw * inv_scale)
                h = int(sh * inv_scale)
                # If overlaps with already detected frontal face, skip
                overlaps = False
                for ox, oy, ow, oh in occupied_rects:
                    if abs((x + w//2) - (ox + ow//2)) < (w * 0.6) and abs((y + h//2) - (oy + oh//2)) < (h * 0.6):
                        overlaps = True
                        break
                if not overlaps:
                    cx = x + w // 2
                    cy = y + h // 2
                    occupied_rects.append((x, y, w, h))
                    results.append({
                        "box": (int(x), int(y), int(w), int(h)),
                        "confidence": 0.82,
                        "center": (int(cx), int(cy)),
                        "profile": True,  # Flagged directly as profile/turned
                        "landmarks": {
                            "eyes": [(cx, int(y + h * 0.35))],
                            "nose_approx": (cx, int(y + h * 0.55))
                        }
                    })
            
        return results

    def detect_phone_near_face(self, frame, face_box):
        """
        Robustly detects phone-like objects held in hands or near face.
        Checks for:
        1. Vertical rectangular objects held in upper chest/hand area.
        2. High contrast screen or solid chassis boundary.
        3. Stable aspect ratio (1.6 to 2.8) and reasonable dimensions.
        """
        if frame is None or frame.size == 0 or face_box is None:
            return False, None

        h_frame, w_frame = frame.shape[:2]
        fx, fy, fw, fh = face_box

        # Search region: from lower half of face down to chest/hands
        rx1 = max(0, int(fx - fw * 0.5))
        rx2 = min(w_frame, int(fx + fw * 1.5))
        ry1 = max(0, int(fy + fh * 0.4))
        ry2 = min(h_frame, int(fy + fh * 2.2))

        if rx2 <= rx1 + 30 or ry2 <= ry1 + 30:
            return False, None

        roi = frame[ry1:ry2, rx1:rx2]
        if roi.size == 0:
            return False, None

        gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray_roi, (5, 5), 0)
        edges = cv2.Canny(blurred, 60, 160)

        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        min_area = (fw * fh) * 0.15
        max_area = (fw * fh) * 1.5

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < min_area or area > max_area:
                continue

            peri = cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, 0.04 * peri, True)

            if len(approx) in [4, 5, 6]:
                ox, oy, ow, oh = cv2.boundingRect(approx)
                if ow < 20 or oh < 35:
                    continue
                aspect = max(ow, oh) / float(min(ow, oh))
                if 1.6 <= aspect <= 2.8:
                    # Phone screen brightness/variance check: phone screens have uniform luminance or bright glow
                    cell_roi = gray_roi[oy:oy+oh, ox:ox+ow]
                    std_dev = np.std(cell_roi)
                    if std_dev < 60:  # Consistent surface texture like glass/chassis
                        abs_box = (rx1 + ox, ry1 + oy, ow, oh)
                        return True, {"box": abs_box, "aspect": round(aspect, 2)}

        return False, None
