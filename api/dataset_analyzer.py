import os
import glob
from pathlib import Path
from collections import defaultdict
import random

SUPPORTED_EXTENSIONS = {'.jpg', '.jpeg', '.png'}

def get_image_files(directory):
    files = []
    for ext in SUPPORTED_EXTENSIONS:
        # Search recursively
        files.extend(glob.glob(os.path.join(directory, f'**/*{ext}'), recursive=True))
        files.extend(glob.glob(os.path.join(directory, f'**/*{ext.upper()}'), recursive=True))
    return files

def analyze_dataset(dataset_dir="dataset"):
    """
    Analyzes a dataset directory to infer its structure and dynamically build
    training and validation subsets.
    
    Expected configurations:
    1: dataset/plumbing/, dataset/electrical/
    2: dataset/train/plumbing/, dataset/test/plumbing/
    3: mixed (not fully supported without labels file, defaults back to folder names)
    
    Returns:
        dict: {
            "classes": ["plumbing", "electrical", ...],
            "train": {"classA": [paths], "classB": [paths]},
            "val": {"classA": [paths], "classB": [paths]}
        }
    """
    if not os.path.exists(dataset_dir):
        print(f"Dataset directory '{dataset_dir}' not found.")
        return None

    # Find all images
    all_images = get_image_files(dataset_dir)
    print(f"Found {len(all_images)} supported images in '{dataset_dir}'")
    
    if not all_images:
        return None

    train_data = defaultdict(list)
    val_data = defaultdict(list)
    
    # Analyze structure from paths
    # Heuristic: the deepest folder name before the file is likely the class name.
    # The parent of that folder might indicate split (train/test/val).
    
    for img_path in all_images:
        path_parts = list(Path(img_path).parts)
        if len(path_parts) < 2:
            continue
            
        file_name = path_parts[-1]
        parent_dir = path_parts[-2].lower()
        
        class_name = None
        split = None
        
        if parent_dir in ['train', 'test', 'val', 'validation', 'dataset']:
            if len(path_parts) >= 3:
                grandparent = path_parts[-3].lower()
                class_name = grandparent
                split = parent_dir
            else:
                class_name = 'unknown'
        else:
            class_name = parent_dir
            if len(path_parts) >= 3:
                grandparent = path_parts[-3].lower()
                if grandparent in ['train', 'test', 'val', 'validation']:
                    split = grandparent
                    
        # Map related names to standardized classes
        if 'plumb' in class_name:
            class_name = 'plumbing'
        elif 'electr' in class_name:
            class_name = 'electrical'
        elif class_name in ['train', 'test', 'val', 'validation']:
            class_name = 'unknown'
            
        if split in ['val', 'test', 'validation']:
            val_data[class_name].append(img_path)
        else:
            train_data[class_name].append(img_path)

    # Normalize classes across splits
    all_classes = set(train_data.keys()).union(set(val_data.keys()))
    
    # Auto-split if missing validation data
    for cls in all_classes:
        if not val_data[cls] and train_data[cls]:
            print(f"Auto-splitting class '{cls}' (80/20)")
            random.shuffle(train_data[cls])
            split_idx = int(len(train_data[cls]) * 0.8)
            val_data[cls] = train_data[cls][split_idx:]
            train_data[cls] = train_data[cls][:split_idx]

    # Filter out empty classes
    class_list = [cls for cls in all_classes if (train_data[cls] or val_data[cls])]
    
    print(f"Detected classes: {class_list}")
    for cls in class_list:
        print(f"  - {cls}: {len(train_data.get(cls, []))} train, {len(val_data.get(cls, []))} val")

    return {
        "classes": sorted(class_list),
        "train": dict(train_data),
        "val": dict(val_data)
    }

if __name__ == "__main__":
    analyze_dataset()
