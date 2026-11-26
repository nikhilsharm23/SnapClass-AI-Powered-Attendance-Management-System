import json

import dlib
import face_recognition_models
import numpy as np
import streamlit as st
from PIL import Image, ImageOps
from scipy.optimize import linear_sum_assignment

from src.Database.db import get_face_rows

MATCH_THRESHOLD = 0.6
MAX_REASSIGNMENT_GAP = 0.08
EMBEDDING_SIZE = 128
MAX_DETECTION_DIMENSION = 1920


@st.cache_resource
def load_dlib_models():
    detector = dlib.get_frontal_face_detector()
    sp = dlib.shape_predictor(face_recognition_models.pose_predictor_model_location())
    facerec = dlib.face_recognition_model_v1(
        face_recognition_models.face_recognition_model_location()
    )
    return detector, sp, facerec


def get_face_embeddings(image_rgb, upsample=0):
    detector, sp, facerec = load_dlib_models()
    if isinstance(image_rgb, Image.Image):
        image_rgb = np.asarray(ImageOps.exif_transpose(image_rgb).convert("RGB"))
    image_rgb = np.ascontiguousarray(image_rgb, dtype=np.uint8)
    height, width = image_rgb.shape[:2]
    scale = min(1.0, MAX_DETECTION_DIMENSION / max(height, width))
    if scale < 1.0:
        detect_size = (max(1, round(width * scale)), max(1, round(height * scale)))
        scale_x = detect_size[0] / width
        scale_y = detect_size[1] / height
        detection_image = np.asarray(
            Image.fromarray(image_rgb).resize(detect_size, Image.Resampling.BILINEAR)
        )
    else:
        detection_image = image_rgb

    detected_rectangles = detector(detection_image, upsample)
    if scale < 1.0:
        faces = [
            dlib.rectangle(
                max(0, round(face.left() / scale_x)),
                max(0, round(face.top() / scale_y)),
                min(width - 1, round(face.right() / scale_x)),
                min(height - 1, round(face.bottom() / scale_y)),
            )
            for face in detected_rectangles
        ]
    else:
        faces = detected_rectangles
    return [
        np.asarray(facerec.compute_face_descriptor(image_rgb, sp(image_rgb, face)), dtype=np.float64)
        for face in faces
    ]


def _parse_embedding(raw):
    if isinstance(raw, str):
        raw = json.loads(raw)
    arr = np.asarray(raw, dtype=np.float64)
    return arr if arr.shape == (EMBEDDING_SIZE,) else None


@st.cache_resource
def get_known_faces():
    ids, vectors, skipped = [], [], 0

    for row in get_face_rows():
        sid = row.get("student_id")
        raw = row.get("face_embedding")
        if sid is None or not raw:
            continue
        try:
            vec = _parse_embedding(raw)
        except (ValueError, TypeError):
            vec = None
        if vec is None:
            skipped += 1
            continue
        ids.append(sid)
        vectors.append(vec)

    matrix = np.vstack(vectors) if vectors else np.empty((0, EMBEDDING_SIZE))
    return ids, matrix, skipped


def predict_attendance(pil_image, upsample=0, allowed_student_ids=None):
    """Returns: (present_ids: set, known_ids: list, num_faces: int)"""
    if isinstance(pil_image, Image.Image):
        pil_image = ImageOps.exif_transpose(pil_image).convert("RGB")
    img = np.ascontiguousarray(pil_image, dtype=np.uint8)
    encodings = get_face_embeddings(img, upsample=upsample)

    known_ids, matrix, skipped = get_known_faces()
    if skipped:
        st.warning(f"{skipped} students have invalid face data and were skipped.")

    if allowed_student_ids is not None:
        allowed = set(allowed_student_ids)
        keep = [index for index, student_id in enumerate(known_ids) if student_id in allowed]
        known_ids = [known_ids[index] for index in keep]
        matrix = matrix[keep]

    present = set()
    if not encodings or not known_ids:
        return present, known_ids, len(encodings)

    # Match all faces together so two people cannot both consume the same
    # student's profile. Dummy columns allow genuinely unmatched faces.
    distances = np.linalg.norm(
        np.asarray(encodings, dtype=np.float64)[:, None, :] - matrix[None, :, :],
        axis=2,
    )
    face_count, student_count = distances.shape
    unmatched_cost = MATCH_THRESHOLD + 1e-4
    costs = np.full((face_count, student_count + face_count), unmatched_cost)
    costs[:, :student_count] = np.where(
        distances <= MATCH_THRESHOLD,
        distances,
        MATCH_THRESHOLD + 1.0,
    )
    face_indices, student_indices = linear_sum_assignment(costs)
    for face_idx, student_idx in zip(face_indices, student_indices):
        if student_idx >= student_count:
            continue
        distance = distances[face_idx, student_idx]
        if distance > MATCH_THRESHOLD:
            continue

        nearest_idx = int(np.argmin(distances[face_idx]))
        # Only assign a face to a non-nearest profile when the alternatives
        # are genuinely close; otherwise leave it unmatched instead of guessing.
        if (
            student_idx != nearest_idx
            and distance - distances[face_idx, nearest_idx] > MAX_REASSIGNMENT_GAP
        ):
            continue
        present.add(known_ids[student_idx])

    return present, known_ids, len(encodings)
