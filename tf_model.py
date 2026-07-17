# tf_model.py
import tensorflow as tf
import tensorflow_hub as hub
import numpy as np
from PIL import Image

model = hub.load("https://tfhub.dev/google/tf2-preview/mobilenet_v2/classification/4")
labels_path = tf.keras.utils.get_file(
    "ImageNetLabels.txt",
    "https://storage.googleapis.com/download.tensorflow.org/data/ImageNetLabels.txt"
)
imagenet_labels = np.array(open(labels_path).read().splitlines())

def classify_image_tf(image_path):
    img = Image.open(image_path).resize((224, 224))
    arr = np.array(img) / 255.0
    if arr.shape[-1] == 4:               # remove alpha channel
        arr = arr[..., :3]
    arr = np.expand_dims(arr, 0).astype(np.float32)
    preds = model(arr)
    idx = np.argmax(preds)
    return imagenet_labels[idx]

if __name__ == "__main__":
    import sys
    # If you drag & drop an image or pass a filename, use it
    if len(sys.argv) > 1:
        path = sys.argv[1]
    else:
        # otherwise use a file that EXISTS in your folder, for example:
        path = "test_cyclone_image.jpg"
    print("TensorFlow prediction:", classify_image_tf(path))