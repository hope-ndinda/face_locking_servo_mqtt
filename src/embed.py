# src/embed.py
"""
ArcFace embedding using ONNXRuntime.
Auto-detects model input layout (NHWC vs NCHW).
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Tuple
import cv2
import numpy as np
import onnxruntime as ort


# -------------------------
# Data container
# -------------------------
@dataclass
class EmbeddingResult:
    embedding: np.ndarray
    norm_before: float
    dim: int


# -------------------------
# Embedder
# -------------------------
class ArcFaceEmbedderONNX:
    """
    ArcFace ONNX embedder.
    Input: aligned 112x112 BGR image
    Output: L2-normalized embedding
    """

    def __init__(
        self,
        model_path: str = "models/embedder_arcface.onnx",
        input_size: Tuple[int, int] = (112, 112),
        debug: bool = True,
    ):
        self.in_w, self.in_h = input_size
        self.debug = debug

        self.sess = ort.InferenceSession(
            model_path,
            providers=["CPUExecutionProvider"],
        )

        inp = self.sess.get_inputs()[0]
        self.in_name = inp.name
        self.out_name = self.sess.get_outputs()[0].name
        self.input_shape = inp.shape

        # 🔍 AUTO-DETECT LAYOUT
        if len(self.input_shape) == 4 and self.input_shape[1] == 3:
            self.layout = "NCHW"
        else:
            self.layout = "NHWC"

        if self.debug:
            print("[embed] model input shape:", self.input_shape)
            print("[embed] detected layout:", self.layout)

    # -------------------------
    # Preprocess
    # -------------------------
    def _preprocess(self, aligned_bgr: np.ndarray) -> np.ndarray:
        # Resize if needed
        if aligned_bgr.shape[:2] != (self.in_h, self.in_w):
            aligned_bgr = cv2.resize(aligned_bgr, (self.in_w, self.in_h))

        # BGR → RGB
        rgb = cv2.cvtColor(aligned_bgr, cv2.COLOR_BGR2RGB)
        rgb = rgb.astype(np.float32)

        # ArcFace normalization
        rgb = (rgb - 127.5) / 128.0

        if self.layout == "NCHW":
            # (1, 3, 112, 112)
            x = np.transpose(rgb, (2, 0, 1))
            x = np.expand_dims(x, axis=0)
        else:
            # (1, 112, 112, 3)
            x = np.expand_dims(rgb, axis=0)

        return np.ascontiguousarray(x, dtype=np.float32)

    @staticmethod
    def _l2_normalize(v: np.ndarray, eps: float = 1e-12):
        n = float(np.linalg.norm(v) + eps)
        return (v / n).astype(np.float32), n

    # -------------------------
    # Embed
    # -------------------------
    def embed(self, aligned_bgr: np.ndarray) -> EmbeddingResult:
        x = self._preprocess(aligned_bgr)

        y = self.sess.run(
            [self.out_name],
            {self.in_name: x},
        )[0]

        v = y.reshape(-1).astype(np.float32)
        v_norm, n0 = self._l2_normalize(v)

        return EmbeddingResult(
            embedding=v_norm,
            norm_before=n0,
            dim=v_norm.size,
        )
