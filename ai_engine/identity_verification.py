"""
Student Identity Verification Engine (Biometric Feature Matching)
Establishes verifiable student identity beyond single-face detection.
Compares detected face crops with enrolled profile photos using multi-channel
color histograms, structural gradients, and ORB feature descriptors.
"""

import os
import cv2
import numpy as np
from pathlib import Path


class StudentIdentityVerifier:
    def __init__(self, match_threshold=0.60):
        self.match_threshold = match_threshold
        # Cache enrolled student biometric signatures: student_id -> { "name": ..., "hist": ..., "orb_des": ... }
        self.enrolled_signatures = {}
        self.orb = cv2.ORB_create(nfeatures=250)
        self.bf_matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)

    def extract_features(self, face_image):
        """
        Extracts multi-cue biometric descriptors from a face crop:
        1. Multi-channel normalized HSV color & luminance histogram
        2. ORB invariant local keypoint descriptors
        """
        if face_image is None or face_image.size == 0:
            return None

        # Standardize face patch dimensions
        face_std = cv2.resize(face_image, (120, 120), interpolation=cv2.INTER_AREA)

        # 1. Color / Skin-tone histogram
        hsv = cv2.cvtColor(face_std, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [24, 24], [0, 180, 0, 256])
        cv2.normalize(hist, hist, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)

        # 2. Structural ORB keypoints
        gray = cv2.cvtColor(face_std, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)
        _, descriptors = self.orb.detectAndCompute(gray, None)

        return {
            "hist": hist,
            "descriptors": descriptors
        }

    def enroll_student(self, student_id, student_name, photo_path):
        """
        Enrolls a student's profile photo into the biometric feature registry.
        """
        if not photo_path or not os.path.exists(photo_path):
            return False

        try:
            img = cv2.imread(photo_path)
            if img is None:
                return False

            features = self.extract_features(img)
            if features is not None:
                self.enrolled_signatures[student_id] = {
                    "name": student_name,
                    "features": features
                }
                return True
        except Exception as e:
            print(f"[!] Error enrolling student {student_id}: {e}")
        return False

    def load_session_roster(self, students_list):
        """
        Bulk enrolls all students assigned to a classroom session.
        students_list: list of dicts with 'student_id', 'student_name', and optional 'photo_path'.
        """
        for s in students_list:
            sid = s.get("student_id")
            sname = s.get("student_name") or s.get("full_name") or f"Student #{sid}"
            photo = s.get("photo_path")
            if sid and photo:
                self.enroll_student(sid, sname, photo)

    def compare_faces(self, features_live, features_ref):
        """
        Computes composite similarity score between live face crop and enrolled profile.
        Returns float similarity between 0.0 and 1.0.
        """
        if features_live is None or features_ref is None:
            return 0.0

        # 1. Histogram correlation (0 to 1)
        hist_sim = cv2.compareHist(features_live["hist"], features_ref["hist"], cv2.HISTCMP_CORREL)
        hist_sim = float(max(0.0, hist_sim))

        # 2. ORB structural descriptor matching
        des_live = features_live.get("descriptors")
        des_ref = features_ref.get("descriptors")

        if des_live is None and des_ref is None:
            orb_sim = 1.0 if hist_sim > 0.9 else 0.5
        elif des_live is not None and des_ref is not None and len(des_live) > 5 and len(des_ref) > 5:
            try:
                matches = self.bf_matcher.match(des_live, des_ref)
                if matches:
                    good_matches = [m for m in matches if m.distance < 60]
                    orb_sim = min(1.0, len(good_matches) / max(10, min(len(des_live), len(des_ref))))
            except Exception:
                orb_sim = 0.5
        else:
            orb_sim = 0.5

        # Weighted composite biometric confidence
        composite_score = (0.65 * hist_sim) + (0.35 * orb_sim)
        return float(np.clip(composite_score, 0.0, 1.0))

    def verify_face(self, face_crop, candidate_student_ids=None):
        """
        Verifies a detected face against enrolled students.
        Returns:
            matched_id: student_id or None
            matched_name: student_name or 'Unverified'
            confidence: float (0.0 to 1.0)
            method: 'biometric_feature_match' or 'unassigned_tracker'
        """
        if not self.enrolled_signatures or face_crop is None or face_crop.size == 0:
            return None, "Unverified Participant", 0.0, "unassigned_tracker"

        live_features = self.extract_features(face_crop)
        if live_features is None:
            return None, "Unverified Participant", 0.0, "unassigned_tracker"

        best_score = 0.0
        best_id = None
        best_name = None

        targets = candidate_student_ids if candidate_student_ids else self.enrolled_signatures.keys()

        for sid in targets:
            if sid not in self.enrolled_signatures:
                continue
            ref_data = self.enrolled_signatures[sid]
            score = self.compare_faces(live_features, ref_data["features"])

            if score > best_score:
                best_score = score
                best_id = sid
                best_name = ref_data["name"]

        if best_score >= self.match_threshold:
            return best_id, best_name, round(best_score, 2), "biometric_feature_match"
        
        return None, "Unverified (Low Confidence)", round(best_score, 2), "unassigned_tracker"
