import os

# Global variables to cache model in memory for fast inference <1s
_MODEL = None
_CLASSES = []

def _load_model():
    global _MODEL, _CLASSES
    if _MODEL is not None:
        return True
        
    try:
        import tensorflow as tf
        import numpy as np # Move here
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        model_path = os.path.join(base_dir, "model", "issue_classifier.h5")
        classes_path = os.path.join(base_dir, "model", "classes.txt")
        
        if not os.path.exists(model_path):
            print(f"Warning: Model not found at {model_path}. Please train a model first.")
            return False
            
        # Load the saved Keras model
        _MODEL = tf.keras.models.load_model(model_path)
        
        # Load classes
        if os.path.exists(classes_path):
            with open(classes_path, 'r') as f:
                _CLASSES = [line.strip() for line in f if line.strip()]
        else:
            _CLASSES = ['electrical', 'plumbing']
            
        print("AI Model loaded successfully into memory.")
        return True
    except (ImportError, ModuleNotFoundError):
        print("Required AI libraries (TensorFlow/NumPy) not installed. AI features will be disabled.")
        return False
    except Exception as e:
        print(f"Error loading model: {e}")
        return False

def predict_issue(image_path):
    """
    Predicts the issue category for a given image.
    If the model hasn't been trained yet or is missing, returns a default fallback.
    """
    if not _load_model():
        print("Model not loaded, falling back to default categorization.")
        return {
            "category": "plumbing",
            "confidence": 0.50
        }
        
    try:
        import tensorflow as tf
        import numpy as np
        # Load image via TF
        img = tf.io.read_file(image_path)
        img = tf.image.decode_image(img, channels=3, expand_animations=False)
        img = tf.image.resize(img, [224, 224])
        
        # Preprocess (MobileNetV2 specific: [-1, 1])
        img_array = tf.keras.applications.mobilenet_v2.preprocess_input(img)
        img_array = tf.expand_dims(img_array, 0)
        
        # Predict
        predictions = _MODEL.predict(img_array, verbose=0)
        
        # Interpret
        pred_probs = predictions[0]
        class_idx = np.argmax(pred_probs)
        confidence = float(pred_probs[class_idx])
        
        # Mapping for aggregation
        agg_map = {
            'ceiling_fan': 'electrical',
            'light_bulb': 'electrical',
            'socketn': 'electrical',
            'television': 'electrical',
            'bulb': 'electrical',
            'fan': 'electrical',
            'fridge': 'electrical',
            'socket': 'electrical',
            'plumbing': 'plumbing'
        }
        
        if class_idx < len(_CLASSES):
            predicted_class = _CLASSES[class_idx]
            category = agg_map.get(predicted_class, predicted_class)
        else:
            category = "unknown"
            
        return {
            "category": category,
            "confidence": round(confidence, 4)
        }
        
    except Exception as e:
        print(f"Error during prediction: {e}")
        return {
            "category": "unknown",
            "confidence": 0.0
        }
