from __future__ import annotations

import base64
import io
import logging
import os
import sys
import threading
import time
from pathlib import Path


logger = logging.getLogger(__name__)


class DiffusersImageService:
    """Generate article cover images with the Diffusers source in this repo."""

    def __init__(self) -> None:
        self.source_dir = Path(__file__).resolve().parents[1] / "diffusers-main" / "src"
        self.model_id = os.getenv("DIFFUSERS_MODEL_ID", "stabilityai/sd-turbo")
        self._pipeline = None
        self._retry_after = 0.0
        self._load_lock = threading.Lock()

    def generate(self, prompt: str) -> str:
        pipeline = self._load_pipeline()
        if pipeline is None:
            return ""

        try:
            image = pipeline(
                prompt=prompt,
                num_inference_steps=4,
                guidance_scale=0.0,
                width=512,
                height=512,
            ).images[0]
            output = io.BytesIO()
            image.convert("RGB").save(output, format="PNG", optimize=True)
            encoded = base64.b64encode(output.getvalue()).decode("ascii")
            return f"data:image/png;base64,{encoded}"
        except Exception as exc:
            logger.warning("Local Diffusers cover generation failed: %s", exc)
            return ""

    def _load_pipeline(self):
        if self._pipeline is not None:
            return self._pipeline
        if time.monotonic() < self._retry_after:
            return None

        with self._load_lock:
            if self._pipeline is not None:
                return self._pipeline
            if time.monotonic() < self._retry_after:
                return None
            self._retry_after = time.monotonic() + 60

            if not self.source_dir.is_dir():
                logger.warning("The vendored Diffusers source folder is missing: %s", self.source_dir)
                return None

            source_path = str(self.source_dir)
            if source_path not in sys.path:
                sys.path.insert(0, source_path)

            try:
                import torch
                from diffusers import DiffusionPipeline

                use_cuda = torch.cuda.is_available()
                dtype = torch.float16 if use_cuda else torch.float32
                pipeline = DiffusionPipeline.from_pretrained(
                    self.model_id,
                    dtype=dtype,
                    variant="fp16",
                )
                if use_cuda:
                    pipeline.to("cuda")
                    pipeline.enable_attention_slicing()
                    pipeline.enable_vae_slicing()
                self._pipeline = pipeline
                self._retry_after = 0.0
                logger.info(
                    "Loaded local Diffusers model %s on %s.",
                    self.model_id,
                    "CUDA" if use_cuda else "CPU",
                )
            except Exception as exc:
                logger.warning("Could not load local Diffusers model %s: %s", self.model_id, exc)

            return self._pipeline
