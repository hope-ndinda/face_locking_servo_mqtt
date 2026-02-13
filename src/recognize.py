import cv2
import numpy as np
import onnxruntime as ort
from pathlib import Path

DB_PATH = Path("data/db/face_db.npz")

ACCEPT_SIM = 0.36
HOLD_FRAMES = 12

# per-face memory: track_id → {name, sim, ttl}
_MEMORY = {}

def load_db():
    if not DB_PATH.exists():
        return {}
    data = np.load(DB_PATH, allow_pickle=True)
    return {k: data[k].astype(np.float32) for k in data.files}

_DB = load_db()


class ArcFaceEmbedder:
    def __init__(self):
        self.sess = ort.InferenceSession(
            "models/embedder_arcface.onnx",
            providers=["CPUExecutionProvider"]
        )
        self.in_name = self.sess.get_inputs()[0].name
        self.out_name = self.sess.get_outputs()[0].name

    def embed(self, img):
        img = cv2.resize(img, (112, 112))
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32)
        img = (img - 127.5) / 128.0
        x = img[None, ...]
        y = self.sess.run([self.out_name], {self.in_name: x})[0]
        v = y.reshape(-1)
        return v / (np.linalg.norm(v) + 1e-12)


_EMBEDDER = ArcFaceEmbedder()


def recognize_face(face_img, track_id):
    """
    Stable recognition with per-face temporal memory.
    """

    emb = _EMBEDDER.embed(face_img)

    best_name = "UNKNOWN"
    best_sim = 0.0

    for name, ref in _DB.items():
        sim = float(np.dot(emb, ref))
        if sim > best_sim:
            best_sim = sim
            best_name = name

    mem = _MEMORY.get(track_id)

    # ACCEPT
    if best_sim >= ACCEPT_SIM:
        _MEMORY[track_id] = {
            "name": best_name,
            "sim": best_sim,
            "ttl": HOLD_FRAMES
        }
        return best_name, best_sim

    # HOLD previous
    if mem and mem["ttl"] > 0:
        mem["ttl"] -= 1
        return mem["name"], mem["sim"]

    # RELEASE
    _MEMORY.pop(track_id, None)
    return "UNKNOWN", best_sim
