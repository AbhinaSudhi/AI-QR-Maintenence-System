import os
from dataset_analyzer import analyze_dataset

def build_model(num_classes):
    try:
        import tensorflow as tf
        from tensorflow.keras.applications import MobileNetV2
        from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout
        from tensorflow.keras.models import Model
        
        base_model = MobileNetV2(weights='imagenet', include_top=False, input_shape=(224, 224, 3))
        base_model.trainable = False
        
        x = base_model.output
        x = GlobalAveragePooling2D()(x)
        x = Dense(128, activation='relu')(x)
        x = Dropout(0.5)(x)
        predictions = Dense(num_classes, activation='softmax')(x)
        
        model = Model(inputs=base_model.input, outputs=predictions)
        model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
        return model
    except ImportError:
        print("Error: TensorFlow must be installed to build or train the model.")
        return None

def create_tf_dataset(data_dict, class_indices, batch_size=32, is_training=True):
    try:
        import tensorflow as tf
    except ImportError:
        return None
        
    paths = []
    labels = []
    
    for cls_name, cls_paths in data_dict.items():
        if cls_name not in class_indices:
            continue
        label = class_indices[cls_name]
        for p in cls_paths:
            paths.append(p)
            labels.append(label)
            
    if not paths:
        return None
        
    dataset = tf.data.Dataset.from_tensor_slices((paths, labels))
    
    def load_and_preprocess(path, label):
        image = tf.io.read_file(path)
        image = tf.image.decode_image(image, channels=3, expand_animations=False)
        image = tf.image.resize(image, [224, 224])
        image = tf.keras.applications.mobilenet_v2.preprocess_input(image) 
        label = tf.one_hot(label, len(class_indices))
        return image, label

    dataset = dataset.map(load_and_preprocess, num_parallel_calls=tf.data.AUTOTUNE)
    if is_training:
        dataset = dataset.shuffle(buffer_size=1000)
    dataset = dataset.batch(batch_size).prefetch(tf.data.AUTOTUNE)
    return dataset

def train_model(dataset_path="dataset", output_model_path="../model/issue_classifier.h5", epochs=15):
    try:
        import tensorflow as tf
    except ImportError:
        print("TensorFlow not found. Cannot train.")
        return

    print("Analyzing dataset structure...")
    dataset_info = analyze_dataset(dataset_path)
    if not dataset_info or not dataset_info["classes"]:
        print("Could not find a valid dataset.")
        return
        
    classes = dataset_info["classes"]
    class_indices = {cls: i for i, cls in enumerate(classes)}
    
    train_ds = create_tf_dataset(dataset_info["train"], class_indices, is_training=True)
    val_ds = create_tf_dataset(dataset_info["val"], class_indices, is_training=False)
    
    if not train_ds:
        return
        
    model = build_model(len(classes))
    if not model: return
    
    os.makedirs(os.path.dirname(output_model_path), exist_ok=True)
    callbacks = [
        tf.keras.callbacks.ModelCheckpoint(output_model_path, save_best_only=True, monitor='val_loss'),
        tf.keras.callbacks.EarlyStopping(patience=3, restore_best_weights=True)
    ]
    
    history = model.fit(train_ds, epochs=epochs, callbacks=callbacks, validation_data=val_ds if val_ds else None)
    print(f"Training complete. Model saved to {output_model_path}")

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dataset_dir = os.path.join(base_dir, "dataset")
    model_output = os.path.join(base_dir, "model", "issue_classifier.h5")
    train_model(dataset_path=dataset_dir, output_model_path=model_output)
