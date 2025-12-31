#!/usr/bin/env python3
"""
Comprehensive gear detection and visualization.

Detects people and snowboarding/skiing gear in images:
- Person
- Jacket (estimated from upper body)
- Helmet (estimated from head region)
- Gloves (estimated from hand regions)
- Snowboard/Skis (if visible)
- Snow Pants (estimated from lower body)

Usage:
    python detect_gear.py --image test_images/snowboarding_016.jpeg
"""

import argparse
import cv2
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from gear_embedder import GearEmbedder
from typing import List, Dict, Tuple


class GearDetector:
    """Comprehensive gear detection for snowboarding/skiing."""

    # YOLO COCO class IDs
    COCO_PERSON = 0
    COCO_SKIS = 35
    COCO_SNOWBOARD = 36
    COCO_SPORTS_BALL = 37

    # Colors for visualization (BGR)
    COLORS = {
        'person': (255, 0, 0),      # Blue
        'jacket': (0, 255, 0),      # Green
        'helmet': (0, 165, 255),    # Orange
        'gloves': (255, 0, 255),    # Magenta
        'pants': (255, 255, 0),     # Cyan
        'snowboard': (0, 0, 255),   # Red
        'skis': (128, 0, 128),      # Purple
    }

    def __init__(self, embedder: GearEmbedder):
        self.embedder = embedder

    def detect_all_objects(self, image_path: str, conf_threshold: float = 0.3) -> List[Dict]:
        """
        Detect all objects using YOLO.

        Returns detections for person, skis, snowboard, etc.
        """
        results = self.embedder.yolo(image_path, verbose=False)
        detections = []

        for result in results:
            boxes = result.boxes
            for box in boxes:
                cls_id = int(box.cls)
                conf = float(box.conf)

                if conf < conf_threshold:
                    continue

                xyxy = box.xyxy[0].cpu().numpy()

                # Map class ID to name
                class_name = result.names[cls_id]

                detections.append({
                    'class_id': cls_id,
                    'class_name': class_name,
                    'confidence': conf,
                    'bbox': xyxy.tolist()
                })

        return detections

    def segment_person_into_gear(
        self,
        person_bbox: List[float],
        image_shape: Tuple[int, int]
    ) -> Dict[str, List[float]]:
        """
        Segment a person detection into gear regions.

        Estimates locations of:
        - Helmet (top 15% of person)
        - Jacket (next 30% of person)
        - Gloves (side regions at mid-height)
        - Pants (bottom 40% of person)

        Args:
            person_bbox: [x1, y1, x2, y2] of person
            image_shape: (height, width) of image

        Returns:
            Dict mapping gear type to bbox
        """
        x1, y1, x2, y2 = person_bbox
        person_width = x2 - x1
        person_height = y2 - y1

        img_h, img_w = image_shape

        gear_regions = {}

        # Helmet: Top 15% of person
        helmet_height = person_height * 0.15
        gear_regions['helmet'] = [
            x1,
            y1,
            x2,
            min(y1 + helmet_height, img_h)
        ]

        # Jacket: 15-50% from top (35% of person height)
        jacket_start = y1 + helmet_height
        jacket_height = person_height * 0.35
        gear_regions['jacket'] = [
            x1,
            jacket_start,
            x2,
            min(jacket_start + jacket_height, img_h)
        ]

        # Pants: 50-95% from top (45% of person height)
        pants_start = jacket_start + jacket_height
        pants_height = person_height * 0.45
        gear_regions['pants'] = [
            x1,
            pants_start,
            x2,
            min(pants_start + pants_height, img_h)
        ]

        # Gloves: Side regions at jacket level (hands at sides)
        glove_width = person_width * 0.2
        glove_height = person_height * 0.15

        # Left glove
        gear_regions['glove_left'] = [
            max(x1 - glove_width * 0.3, 0),
            jacket_start + jacket_height * 0.5,
            x1 + glove_width,
            min(jacket_start + jacket_height * 0.5 + glove_height, img_h)
        ]

        # Right glove
        gear_regions['glove_right'] = [
            x2 - glove_width,
            jacket_start + jacket_height * 0.5,
            min(x2 + glove_width * 0.3, img_w),
            min(jacket_start + jacket_height * 0.5 + glove_height, img_h)
        ]

        return gear_regions

    def detect_comprehensive_gear(
        self,
        image_path: str,
        conf_threshold: float = 0.3
    ) -> Dict:
        """
        Full gear detection pipeline.

        Returns:
            Dict with 'persons' (list of person+gear dicts) and 'equipment' (snowboard/skis)
        """
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not read image: {image_path}")

        img_h, img_w = image.shape[:2]

        # Detect all objects
        all_detections = self.detect_all_objects(image_path, conf_threshold)

        # Separate persons and equipment
        persons = []
        equipment = []

        for det in all_detections:
            if det['class_name'] == 'person':
                # Segment person into gear regions
                gear_regions = self.segment_person_into_gear(
                    det['bbox'],
                    (img_h, img_w)
                )

                persons.append({
                    'person_bbox': det['bbox'],
                    'person_confidence': det['confidence'],
                    'gear_regions': gear_regions
                })

            elif det['class_name'] in ['snowboard', 'skis', 'sports ball']:
                equipment.append(det)

        return {
            'persons': persons,
            'equipment': equipment,
            'image_path': image_path,
            'image_shape': (img_h, img_w)
        }


def visualize_gear_detection(
    image_path: str,
    detection_results: Dict,
    show_labels: bool = True,
    show_confidence: bool = True
):
    """
    Visualize all detected gear on the image.
    """
    image = cv2.imread(image_path)
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # Draw on a copy
    vis_image = image_rgb.copy()

    persons = detection_results['persons']
    equipment = detection_results['equipment']

    # Draw each person and their gear
    for person_idx, person in enumerate(persons):
        person_bbox = person['person_bbox']
        person_conf = person['person_confidence']
        gear_regions = person['gear_regions']

        # Draw person bounding box (thicker)
        x1, y1, x2, y2 = map(int, person_bbox)
        color = GearDetector.COLORS['person']
        cv2.rectangle(vis_image, (x1, y1), (x2, y2), color, 4)

        if show_labels:
            label = f"Person {person_idx + 1}"
            if show_confidence:
                label += f" ({person_conf:.2f})"
            cv2.putText(vis_image, label, (x1, y1 - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        # Draw gear regions
        for gear_type, bbox in gear_regions.items():
            x1, y1, x2, y2 = map(int, bbox)

            # Get color for this gear type
            base_type = gear_type.replace('_left', '').replace('_right', '')
            if base_type == 'glove':
                color = GearDetector.COLORS['gloves']
            else:
                color = GearDetector.COLORS.get(base_type, (128, 128, 128))

            # Draw thinner box for gear regions
            cv2.rectangle(vis_image, (x1, y1), (x2, y2), color, 2)

            if show_labels:
                label = gear_type.replace('_', ' ').title()
                cv2.putText(vis_image, label, (x1, y1 - 5),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

    # Draw equipment (snowboard, skis)
    for equip in equipment:
        bbox = equip['bbox']
        x1, y1, x2, y2 = map(int, bbox)
        name = equip['class_name']
        conf = equip['confidence']

        color = GearDetector.COLORS.get(name, (255, 255, 255))
        cv2.rectangle(vis_image, (x1, y1), (x2, y2), color, 3)

        if show_labels:
            label = name.title()
            if show_confidence:
                label += f" ({conf:.2f})"
            cv2.putText(vis_image, label, (x1, y1 - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

    return vis_image


def create_legend():
    """Create a legend for gear colors."""
    legend_items = [
        ('Person', GearDetector.COLORS['person']),
        ('Jacket', GearDetector.COLORS['jacket']),
        ('Helmet', GearDetector.COLORS['helmet']),
        ('Gloves', GearDetector.COLORS['gloves']),
        ('Pants', GearDetector.COLORS['pants']),
        ('Snowboard', GearDetector.COLORS['snowboard']),
        ('Skis', GearDetector.COLORS['skis']),
    ]

    # Create small legend image
    legend_height = len(legend_items) * 30 + 20
    legend_width = 200
    legend_img = np.ones((legend_height, legend_width, 3), dtype=np.uint8) * 255

    for idx, (name, color) in enumerate(legend_items):
        y_pos = 20 + idx * 30

        # Draw color box
        cv2.rectangle(legend_img, (10, y_pos - 10), (30, y_pos + 10), color, -1)
        cv2.rectangle(legend_img, (10, y_pos - 10), (30, y_pos + 10), (0, 0, 0), 1)

        # Draw label
        cv2.putText(legend_img, name, (40, y_pos + 5),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)

    return legend_img


def print_detection_summary(detection_results: Dict):
    """Print text summary of detections."""
    print("\n" + "="*60)
    print("DETECTION SUMMARY")
    print("="*60 + "\n")

    persons = detection_results['persons']
    equipment = detection_results['equipment']

    print(f"Total persons detected: {len(persons)}\n")

    for idx, person in enumerate(persons, 1):
        print(f"Person {idx}:")
        print(f"  Confidence: {person['person_confidence']:.2f}")
        print(f"  Detected gear regions:")

        for gear_type in ['helmet', 'jacket', 'glove_left', 'glove_right', 'pants']:
            if gear_type in person['gear_regions']:
                bbox = person['gear_regions'][gear_type]
                print(f"    - {gear_type.replace('_', ' ').title()}: {[int(x) for x in bbox]}")
        print()

    if equipment:
        print(f"Equipment detected: {len(equipment)}\n")
        for equip in equipment:
            print(f"  - {equip['class_name'].title()}: confidence={equip['confidence']:.2f}")
        print()
    else:
        print("No equipment (snowboard/skis) detected\n")

    print("Note: Helmet, jacket, gloves, and pants are ESTIMATED regions")
    print("      based on person body proportions. For accurate detection,")
    print("      fine-tune YOLO on labeled gear dataset.\n")


def main():
    parser = argparse.ArgumentParser(
        description='Detect and visualize snowboarding/skiing gear'
    )
    parser.add_argument(
        '--image',
        type=str,
        required=True,
        help='Path to image'
    )
    parser.add_argument(
        '--conf-threshold',
        type=float,
        default=0.3,
        help='Detection confidence threshold'
    )
    parser.add_argument(
        '--save',
        type=str,
        help='Optional path to save visualization'
    )
    parser.add_argument(
        '--no-labels',
        action='store_true',
        help='Hide labels on visualization'
    )
    parser.add_argument(
        '--no-confidence',
        action='store_true',
        help='Hide confidence scores'
    )

    args = parser.parse_args()

    print("="*60)
    print("COMPREHENSIVE GEAR DETECTION")
    print("="*60)
    print()

    # Initialize
    print("Initializing models...")
    embedder = GearEmbedder(yolo_model='yolov8n.pt')
    detector = GearDetector(embedder)
    print()

    # Detect
    print(f"Analyzing image: {args.image}")
    detection_results = detector.detect_comprehensive_gear(
        args.image,
        conf_threshold=args.conf_threshold
    )

    # Print summary
    print_detection_summary(detection_results)

    # Visualize
    print("Creating visualization...")
    vis_image = visualize_gear_detection(
        args.image,
        detection_results,
        show_labels=not args.no_labels,
        show_confidence=not args.no_confidence
    )

    # Create legend
    legend = create_legend()

    # Display
    fig, axes = plt.subplots(1, 2, figsize=(16, 8),
                            gridspec_kw={'width_ratios': [4, 1]})

    axes[0].imshow(vis_image)
    axes[0].set_title("Detected Gear", fontsize=14, fontweight='bold')
    axes[0].axis('off')

    axes[1].imshow(legend)
    axes[1].set_title("Legend", fontsize=12, fontweight='bold')
    axes[1].axis('off')

    plt.tight_layout()

    # Save if requested
    if args.save:
        plt.savefig(args.save, dpi=150, bbox_inches='tight')
        print(f"\n✓ Saved visualization to: {args.save}")

    plt.show()

    print("\n" + "="*60)
    print("Detection complete!")
    print("="*60)


if __name__ == '__main__':
    main()
