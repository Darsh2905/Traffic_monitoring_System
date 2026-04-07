import os
import shutil
from ultralytics import YOLO
import yaml

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    from roboflow import Roboflow
except ImportError:
    print("Please install roboflow: pip install roboflow")

# Datasets array to download multiple Roboflow sets
DATASETS = [
    {"workspace": "jodaryle-factor-gjkmr", "project": "license-plate-object-detection", "version": 1},
]

def merge_datasets(base_dataset_path, new_dataset_path):
    """Simple YOLO dataset merge utility combining train, val and test folders."""
    for split in ["train", "valid", "test"]:
        src_img = os.path.join(new_dataset_path, split, "images")
        src_lbl = os.path.join(new_dataset_path, split, "labels")
        dst_img = os.path.join(base_dataset_path, split, "images")
        dst_lbl = os.path.join(base_dataset_path, split, "labels")

        if os.path.exists(src_img) and os.path.exists(src_lbl):
            os.makedirs(dst_img, exist_ok=True)
            os.makedirs(dst_lbl, exist_ok=True)
            for file in os.listdir(src_img):
                shutil.copy(os.path.join(src_img, file), os.path.join(dst_img, file))
            for file in os.listdir(src_lbl):
                shutil.copy(os.path.join(src_lbl, file), os.path.join(dst_lbl, file))

def download_and_merge():
    api_key = os.getenv("ROBOFLOW_API_KEY")
    if not api_key:
        print("Set ROBOFLOW_API_KEY to download datasets")
        return "fallback"

    rf = Roboflow(api_key=api_key)
    base_path = "dataset_merged"
    os.makedirs(base_path, exist_ok=True)
    
    for idx, ds in enumerate(DATASETS):
        project = rf.workspace(ds["workspace"]).project(ds["project"])
        version = project.version(ds["version"])
        dataset = version.download("yolov8")
        
        if idx == 0:
            shutil.copytree(dataset.location, base_path, dirs_exist_ok=True)
        else:
            merge_datasets(base_path, dataset.location)
            
    return base_path

def train():
    print("Generating/fetching datasets...")
    data_path = download_and_merge()
            
    print("Starting Multi-Dataset YOLO Training...")
    model = YOLO('yolov8s.pt')
    
    # Check if custom merged dataset exists, else fallback
    yaml_path = f"{data_path}/data.yaml" if os.path.exists(f"{data_path}/data.yaml") else "coco128.yaml"
    
    results = model.train(
        data=yaml_path,
        epochs=100,
        imgsz=640,
        batch=16,
        name='multi_region_plate_model',
        patience=15,
        device="mps",  # 'mps' for Mac silicon or 'cpu' if intel Mac
        verbose=True
    )
    print("Training complete. Weights saved to runs/detect/multi_region_plate_model/weights/best.pt")

if __name__ == "__main__":
    train()
