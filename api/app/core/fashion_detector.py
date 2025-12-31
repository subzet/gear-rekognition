"""
Fashion Detector Module
Uses DeepFashion2 model to detect specific clothing items (jackets, pants)
"""

from pathlib import Path
from typing import Dict, List

from ultralytics import YOLO

from app.core.constants import FASHION_CLASSES, JACKET_CLASSES, PANTS_CLASSES


class FashionDetector:
    """Detect clothing items using DeepFashion2 model."""

    def __init__(self, fashion_model_path: str):
        """
        Initialize the fashion detector.

        Args:
            fashion_model_path: Path to DeepFashion2 YOLO model
        """
        fashion_path = Path(fashion_model_path)
        if not fashion_path.exists():
            raise FileNotFoundError(
                f"Fashion model not found: {fashion_model_path}\n"
                "Download it with: python download_fashion_model.py"
            )

        self.fashion_model = YOLO(str(fashion_path))
        print(f"Loaded Fashion model: {fashion_model_path}")

    def detect_clothing(
        self, image_path: str, conf_threshold: float = 0.25
    ) -> Dict[str, List[Dict]]:
        """
        Detect clothing items using Fashion model.

        Args:
            image_path: Path to image file
            conf_threshold: Confidence threshold for detections

        Returns:
            Dict with lists of detections per category:
            {
                'jackets': [...],
                'pants': [...]
            }
        """
        results = self.fashion_model(image_path, verbose=False)

        clothing_items = {"jackets": [], "pants": []}

        for result in results:
            boxes = result.boxes

            for box in boxes:
                cls_id = int(box.cls)
                conf = float(box.conf)

                if conf < conf_threshold:
                    continue

                xyxy = box.xyxy[0].cpu().numpy().tolist()

                # Map to our categories
                if cls_id in JACKET_CLASSES:  # long_sleeve_top or long_sleeve_outwear
                    clothing_items["jackets"].append(
                        {
                            "bbox": xyxy,
                            "confidence": conf,
                            "fashion_class": FASHION_CLASSES.get(
                                cls_id, f"class_{cls_id}"
                            ),
                        }
                    )
                elif cls_id in PANTS_CLASSES:  # trousers
                    clothing_items["pants"].append(
                        {
                            "bbox": xyxy,
                            "confidence": conf,
                            "fashion_class": FASHION_CLASSES.get(
                                cls_id, f"class_{cls_id}"
                            ),
                        }
                    )

        return clothing_items
