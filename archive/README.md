# Archive Directory

This directory contains **prototype and experimental scripts** from the development phase. These files are kept for reference but are **not part of the production system**.

## Files in This Directory

### `example.py`
- **Purpose**: Original prototype demonstrating basic person detection and indexing
- **Status**: Superseded by `build_fashion_index.py`
- **Why archived**: Used person-based detection (body proportion estimation) instead of Fashion model

### `prototype.ipynb`
- **Purpose**: Jupyter notebook prototype for interactive development
- **Status**: Superseded by production scripts
- **Why archived**: Prototype code, not suitable for production use

### `detect_gear.py`
- **Purpose**: Early attempt at gear detection using YOLO COCO model
- **Status**: Superseded by `detect_with_fashion.py`
- **Why archived**: Could only detect "person", not specific clothing items

### `build_jacket_index.py`
- **Purpose**: Person-based index builder (estimated jacket region from body)
- **Status**: Superseded by `build_fashion_index.py`
- **Why archived**: Achieved only 0.44-0.63 similarity scores (poor)

### `search_by_gear.py`
- **Purpose**: Search with jacket-only photos using person detection
- **Status**: Superseded by `search_fashion_index.py`
- **Why archived**: Person-based approach produced inconsistent results

### `enhanced_search.py`
- **Purpose**: Experimental search with color histogram features
- **Status**: Not needed with Fashion model
- **Why archived**: Color features didn't improve accuracy enough; Fashion model solved the problem

### `confidence_search.py`
- **Purpose**: Search with detection confidence filtering
- **Status**: Confidence filtering now built into Fashion searcher
- **Why archived**: Integrated into production system

## Key Learnings from Prototypes

1. **Person-based detection** (estimating jacket from body proportions) → Poor similarity scores (0.44-0.63)
2. **Fashion model detection** (DeepFashion2) → Good similarity scores (0.78+)
3. **Cross-class matching** needed: Standalone jackets detected as `long_sleeve_outwear` (class 3), worn jackets as `long_sleeve_top` (class 1)

## Production Approach

The production system uses:
- **Detection**: `detect_with_fashion.py` + DeepFashion2 model
- **Indexing**: `build_fashion_index.py`
- **Search**: `search_fashion_index.py`

See main [README.md](../README.md) for current system architecture.
