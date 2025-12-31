import os
import subprocess
from pathlib import Path
from app.config import settings

def ensure_models():
    """Ensure that all required ML models are downloaded and in the correct location."""
    models_dir = Path(settings.MODELS_DIR)
    models_dir.mkdir(exist_ok=True, parents=True)
    
    # Path to the downloader script in the project root
    downloader_script = Path(__file__).parent.parent.parent.parent / "download_fashion_model.py"
    
    # Check for Fashion model
    fashion_model_path = Path(settings.fashion_model_path)
    if not fashion_model_path.exists():
        print(f"📥 Fashion model not found at {fashion_model_path}. Attempting to download...")
        if downloader_script.exists():
            try:
                # Run the downloader script
                subprocess.run(["python3", str(downloader_script)], check=True)
                print("✅ Fashion model downloaded successfully.")
            except Exception as e:
                print(f"❌ Failed to download fashion model: {e}")
        else:
            print(f"❌ Downloader script not found at {downloader_script}")
    else:
        print(f"✅ Fashion model found at {fashion_model_path}")

    # YOLOv8n will be downloaded automatically by ultralytics to the current dir 
    # if it's not found, but we prefer it in the models directory.
    yolo_model_path = Path(settings.yolo_model_path)
    if not yolo_model_path.exists():
        print(f"ℹ️ YOLOv8n model not found at {yolo_model_path}. It will be downloaded on first use.")

