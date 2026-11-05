from pathlib import Path

from app.config import FACE_MATCH_THRESHOLD, MODELS_DIR

try:
    import cv2
    import numpy as np
except Exception:
    cv2 = None
    np = None

_detector = None
_recognizer = None


def _load():
    global _detector, _recognizer
    if cv2 is None:
        raise RuntimeError("opencv unavailable")
    if _detector is None:
        det_path = str(MODELS_DIR / "face_detection_yunet_2023mar.onnx")
        rec_path = str(MODELS_DIR / "face_recognition_sface_2021dec.onnx")
        _detector = cv2.FaceDetectorYN.create(det_path, "", (320, 320), 0.8, 0.3, 5000)
        _recognizer = cv2.FaceRecognizerSF.create(rec_path, "")
    return _detector, _recognizer


def extract_embeddings(image_bytes: bytes) -> list[list[float]]:
    if cv2 is None or np is None:
        return []
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return []
    detector, recognizer = _load()
    h, w = img.shape[:2]
    detector.setInputSize((w, h))
    _, faces = detector.detect(img)
    if faces is None or len(faces) == 0:
        return []
    embeddings = []
    for face in faces:
        aligned = recognizer.alignCrop(img, face)
        feat = recognizer.feature(aligned)
        embeddings.append(feat.flatten().astype(float).tolist())
    return embeddings


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if np is None:
        return 0.0
    va = np.array(a, dtype=np.float64)
    vb = np.array(b, dtype=np.float64)
    na = np.linalg.norm(va)
    nb = np.linalg.norm(vb)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(va, vb) / (na * nb))


def best_match_score(query: list[list[float]], candidates: list[list[float]]) -> float:
    best = 0.0
    for q in query:
        for c in candidates:
            s = cosine_similarity(q, c)
            if s > best:
                best = s
    return best


def matches(query: list[list[float]], candidates: list[list[float]]) -> bool:
    return best_match_score(query, candidates) >= FACE_MATCH_THRESHOLD


def extract_from_path(path: str | Path) -> list[list[float]]:
    data = Path(path).read_bytes()
    return extract_embeddings(data)
