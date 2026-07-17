import tensorflow as tf
import tensorflow_hub as hub

print("⏳ Model load ho raha hai...")
model = hub.load("https://tfhub.dev/google/tf2-preview/mobilenet_v2/classification/4")

@tf.function(input_signature=[tf.TensorSpec(shape=[1, 224, 224, 3], dtype=tf.float32)])
def predict(input):
    return model(input)

print("⏳ TFLite conversion start...")
converter = tf.lite.TFLiteConverter.from_concrete_functions([predict.get_concrete_function()])
converter.optimizations = [tf.lite.Optimize.DEFAULT]
tflite_model = converter.convert()

with open('model.tflite', 'wb') as f:
    f.write(tflite_model)

print("✅ model.tflite ban gaya! Isko Flutter ke assets folder mein daalo.")