"""
Gear Embedding Extraction Module
Detects people/gear in images and extracts visual embeddings using CLIP.
"""

import cv2
import torch
import numpy as np
from typing import List, Dict, Optional, Tuple
from PIL import Image
from ultralytics import YOLO
from transformers import CLIPProcessor, CLIPModel


class GearEmbedder:
    """
    Extracts visual embeddings from gear/clothing in images.

    Uses YOLOv8 for person detection and CLIP for embedding extraction.
    """

    def __init__(
        self,
        yolo_model: str = 'yolov8m.pt',
        clip_model: str = 'openai/clip-vit-base-patch32',
        device: Optional[str] = None
    ):
        """
        Initialize the gear embedder.

        Args:
            yolo_model: YOLOv8 model variant (n, s, m, l, x)
            clip_model: HuggingFace CLIP model identifier
            device: 'cuda', 'cpu', or None (auto-detect)
        """
        # Set device
        if device is None:
            self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        else:
            self.device = device

        print(f"Initializing GearEmbedder on {self.device}...")

        # Load YOLO for person/gear detection
        self.yolo = YOLO(yolo_model)
        print(f"Loaded YOLO model: {yolo_model}")

        # Load CLIP for embedding extraction
        self.clip_model = CLIPModel.from_pretrained(clip_model).to(self.device)
        self.clip_processor = CLIPProcessor.from_pretrained(clip_model)
        self.embedding_dim = self.clip_model.config.projection_dim  # Usually 512
        print(f"Loaded CLIP model: {clip_model} (embedding dim: {self.embedding_dim})")

    def detect_persons(
        self,
        image_path: str,
        conf_threshold: float = 0.5
    ) -> List[Dict]:
        """
        Detect persons in an image using YOLO.

        Args:
            image_path: Path to image file
            conf_threshold: Confidence threshold for detections

        Returns:
            List of detections with bounding boxes and confidence scores
        """
        results = self.yolo(image_path, verbose=False)
        detections = []

        for result in results:
            boxes = result.boxes
            for i, box in enumerate(boxes):
                # YOLO class 0 is 'person' in COCO dataset
                if int(box.cls) == 0 and float(box.conf) >= conf_threshold:
                    xyxy = box.xyxy[0].cpu().numpy()
                    detections.append({
                        'bbox': xyxy.tolist(),  # [x1, y1, x2, y2]
                        'confidence': float(box.conf),
                        'class': 'person'
                    })

        return detections

    def extract_embedding(
        self,
        image: np.ndarray,
        normalize: bool = True
    ) -> np.ndarray:
        """
        Extract CLIP embedding from an image crop.

        Args:
            image: Image as numpy array (BGR format from OpenCV)
            normalize: Whether to L2-normalize the embedding

        Returns:
            Embedding vector (shape: [embedding_dim])
        """
        # Convert BGR to RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(image_rgb)

        # Process with CLIP
        inputs = self.clip_processor(images=pil_image, return_tensors='pt')
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        with torch.no_grad():
            embedding = self.clip_model.get_image_features(**inputs)

        # Convert to numpy
        embedding = embedding.cpu().numpy().flatten()

        # L2 normalization for cosine similarity
        if normalize:
            embedding = embedding / np.linalg.norm(embedding)

        return embedding

    def process_image(
        self,
        image_path: str,
        conf_threshold: float = 0.5,
        crop_padding: float = 0.1,
        focus_upper_body: bool = True
    ) -> List[Dict]:
        """
        Full pipeline: detect persons and extract gear embeddings.

        Args:
            image_path: Path to image file
            conf_threshold: Detection confidence threshold
            crop_padding: Padding around bounding box (fraction)
            focus_upper_body: If True, crop to upper 60% of person (jacket area)

        Returns:
            List of dicts with 'bbox', 'embedding', 'confidence'
        """
        # Read image
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not read image: {image_path}")

        h, w = image.shape[:2]

        # Detect persons
        detections = self.detect_persons(image_path, conf_threshold)

        results = []
        for det in detections:
            x1, y1, x2, y2 = det['bbox']

            # Add padding
            padding_x = (x2 - x1) * crop_padding
            padding_y = (y2 - y1) * crop_padding
            x1 = max(0, int(x1 - padding_x))
            y1 = max(0, int(y1 - padding_y))
            x2 = min(w, int(x2 + padding_x))
            y2 = min(h, int(y2 + padding_y))

            # Focus on upper body (jacket/gear area)
            if focus_upper_body:
                body_height = y2 - y1
                y2 = y1 + int(body_height * 0.6)

            # Crop and resize
            crop = image[y1:y2, x1:x2]

            # Skip very small crops
            if crop.shape[0] < 20 or crop.shape[1] < 20:
                continue

            # Resize to standard size for CLIP
            crop_resized = cv2.resize(crop, (224, 224))

            # Extract embedding
            embedding = self.extract_embedding(crop_resized)

            results.append({
                'bbox': [x1, y1, x2, y2],
                'embedding': embedding,
                'confidence': det['confidence'],
                'crop_shape': crop.shape
            })

        return results

    def batch_process(
        self,
        image_paths: List[str],
        **kwargs
    ) -> Dict[str, List[Dict]]:
        """
        Process multiple images in batch.

        Args:
            image_paths: List of image file paths
            **kwargs: Arguments passed to process_image()

        Returns:
            Dict mapping image_path to list of detection results
        """
        from tqdm import tqdm

        results = {}
        for image_path in tqdm(image_paths, desc="Processing images"):
            try:
                results[image_path] = self.process_image(image_path, **kwargs)
            except Exception as e:
                print(f"Error processing {image_path}: {e}")
                results[image_path] = []

        return results
