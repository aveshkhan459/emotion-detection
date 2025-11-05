import requests
import onnxruntime as ort
import cv2
import numpy as np
import time
from collections import Counter

MODEL_PATH = "model.onnx"
SERVER_URL = "http://10.226.50.248:5000/play"  # Pi IP

EMOTIONS = ["neutral", "happiness", "surprise", "sadness", "anger"]

session = ort.InferenceSession(MODEL_PATH, providers=["CPUExecutionProvider"])
input_name = session.get_inputs()[0].name
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

cap = cv2.VideoCapture(0)

DETECTION_TIME = 3  # seconds to detect emotion
SETTLE_TIME = 2     # short pause for user to settle before next detection
PLAY_TIME = 10      # how long the Pi plays music

emotion_window = []
last_time = time.time()

print("[INFO] Starting emotion detection loop...")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.1, 5)

    for (x, y, w, h) in faces:
        face = gray[y:y+h, x:x+w]
        face = cv2.resize(face, (64, 64))
        face = face.astype("float32") / 255.0
        face = np.expand_dims(face, axis=(0, 1))

        outputs = session.run(None, {input_name: face})
        scores = outputs[0][0]
        emotion = EMOTIONS[np.argmax(scores)]
        emotion_window.append(emotion)

        cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
        cv2.putText(frame, emotion, (x, y-10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    # Every 3 s, send the dominant emotion
    if time.time() - last_time >= DETECTION_TIME and emotion_window:
        dominant = Counter(emotion_window).most_common(1)[0][0]
        print(f"[INFO] Dominant emotion (3s): {dominant}")

        try:
            requests.post(SERVER_URL, json={"emotion": dominant}, timeout=3)
        except Exception as e:
            print("[ERROR] Could not send to server:", e)

        emotion_window.clear()
        # Only pause when music is going to play
        if dominant != "neutral":
            print("[INFO] Waiting for music (10 s playback + 2 s settle)...")
            time.sleep(PLAY_TIME + SETTLE_TIME)
        else:
            # Skip waiting and resume detection immediately
            print("[INFO] Neutral detected — continuing detection...")
        last_time = time.time()

    cv2.imshow("Webcam Feed", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()


