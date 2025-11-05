from flask import Flask, request, jsonify
from pygame import mixer
import threading
import time
import os

app = Flask(__name__)
mixer.init()

music_map = {
    "happiness": "/home/pi/music/happiness.mp3",
    "surprise": "/home/pi/music/surprise.mp3",
    "sadness": "/home/pi/music/sadness.mp3",
    "anger": "/home/pi/music/anger.mp3"
}

current_emotion = None
next_emotion = None
is_playing = False

def play_music(emotion):
    global is_playing, current_emotion, next_emotion

    # Skip neutral instantly
    if emotion == "neutral":
        print("[SKIP] Neutral – no music this round.")
        return

    if emotion not in music_map:
        print(f"[WARN] No track for {emotion}. Skipping.")
        return

    music_file = music_map[emotion]
    if not os.path.exists(music_file):
        print(f"[WARN] Missing file for {emotion}, skipping.")
        return

    is_playing = True
    current_emotion = emotion

    print(f"[PLAY] Now playing: {emotion}")
    mixer.music.load(music_file)
    mixer.music.play()

    time.sleep(10)
    mixer.music.stop()
    print(f"[DONE] Finished playing {emotion}\n")

    is_playing = False

    # Play queued emotion if one was sent mid-playback
    if next_emotion:
        queued = next_emotion
        next_emotion = None
        play_music(queued)

@app.route('/play', methods=['POST'])
def queue_music():
    global next_emotion, is_playing

    data = request.get_json()
    emotion = data.get("emotion")

    if not emotion:
        return jsonify({"error": "Missing emotion"}), 400

    if is_playing:
        next_emotion = emotion
        print(f"[QUEUE] Queued next emotion: {emotion}")
        return jsonify({"status": "queued", "emotion": emotion}), 202
    else:
        threading.Thread(target=play_music, args=(emotion,), daemon=True).start()
        return jsonify({"status": "playing", "emotion": emotion}), 200

if __name__ == '__main__':
    print("🎵 Emotion Server active – detect 3s → play 10s → skip neutral")
    app.run(host='0.0.0.0', port=5000)
