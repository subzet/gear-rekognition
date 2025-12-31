# Utilities Directory

This directory contains **utility scripts** for testing, debugging, and development. These are not part of the core production system but are useful for developers and debugging.

## Files in This Directory

### `show_yolo_detections.py`
**Purpose**: Visualize raw YOLO detections without any processing or estimation

**Usage**:
```bash
python utils/show_yolo_detections.py --image test_images/photo.jpg
```

**Use cases**:
- Debugging: See exactly what YOLO detects (person, snowboard, skis)
- Verification: Check if person is being detected in your images
- Comparison: Compare COCO vs Fashion model detections

---

### `debug_detection.py`
**Purpose**: Debug clothing detection with both COCO and Fashion models

**Usage**:
```bash
python utils/debug_detection.py --image test_images/photo.jpg
```

**Features**:
- Shows COCO detections (green boxes)
- Shows Fashion detections (magenta boxes)
- Prints detection details with confidence scores
- Helps troubleshoot detection issues

**Use cases**:
- Debugging detection failures
- Tuning confidence thresholds
- Understanding model behavior

---

### `download_samples.py`
**Purpose**: Download sample snowboarding/skiing photos from Unsplash API for testing

**Setup**:
1. Get Unsplash API keys from https://unsplash.com/developers
2. Create `.env` file:
   ```
   UNSPLASH_ACCESS_KEY=your_access_key
   UNSPLASH_SECRET_KEY=your_secret_key
   ```

**Usage**:
```bash
python utils/download_samples.py --count 20 --output test_images/
```

**Parameters**:
- `--count`: Number of images to download (default: 10)
- `--output`: Output directory (default: test_images/)
- `--query`: Search query (default: "snowboarding skiing")

**Use cases**:
- Populating test dataset
- Demo preparation
- Testing with diverse images

---

## When to Use These Tools

### During Development
- Use `show_yolo_detections.py` to verify person detection
- Use `debug_detection.py` to troubleshoot clothing detection
- Use `download_samples.py` to build test datasets

### Debugging Issues
- **"No person detected"**: Use `show_yolo_detections.py` to see if YOLO detects anything
- **"No jacket detected"**: Use `debug_detection.py` to see Fashion model results
- **Low similarity scores**: Check if correct regions are being detected

### Testing New Features
- Download fresh test images with `download_samples.py`
- Verify detection quality with debug tools before indexing

---

## Production Note

These utilities are **not required** for the production API. They are development/debugging tools only.

For production detection and search, use:
- `build_fashion_index.py` - Build index
- `search_fashion_index.py` - Search index
- `detect_with_fashion.py` - Standalone detection

See main [README.md](../README.md) for production usage.
