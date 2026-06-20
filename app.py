import os
import cv2
import time
import random
import webbrowser
from flask import Flask, render_template, jsonify, send_file, request
import google.generativeai as genai
from PIL import Image

app = Flask(__name__)

# Replace the text inside quotes with your actual Gemini API key
genai.configure(api_key="AQ.Ab8RN6JG9oo2Ljeo2Txbu7PBuIquNxTq2HA7a_Rn5dFBwM05hA")

RANDOM_MOODS = [
    "You are a friendly, witty companion for elderly people. Keep answers sweet.",
    "You are a very energetic, dramatic, and humorous personal AI assistant."
]

fgbg = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=16, detectShadows=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/ask_pipo', methods=['POST'])
def ask_pipo():
    user_input = request.json.get('text', '').lower().strip()
    if "pipo" in user_input and len(user_input) <= 5:
        return jsonify({"reply": "Hello! Pipo is here. How can I assist you today?"})
    elif "medicine" in user_input or "take pill" in user_input:
        return jsonify({
            "reply": "Can you show me the medicine so that I can tell you the dosages and uses?",
            "action": "camera_prompt"
        })
    elif "talk to my son" in user_input or "talk to my daughter" in user_input or "call" in user_input:
        whatsapp_url = "https://wa.me/919835171510?text=Hello,%20your%20parent%20wants%20to%20talk%20to%20you."
        webbrowser.open_new_tab(whatsapp_url)
        return jsonify({"reply": "Opening WhatsApp to call your family...", "action": "whatsapp_call"})
    else:
        try:
            random_mood = random.choice(RANDOM_MOODS)
            model = genai.GenerativeModel(model_name="gemini-2.5-flash", system_instruction=random_mood)
            response = model.generate_content(user_input)
            return jsonify({"reply": response.text})
        except Exception as e:
            return jsonify({"reply": f"Gemini API Error: {str(e)}"})

@app.route('/analyze_medicine', methods=['POST'])
def analyze_medicine():
    img_path = "captured_photo.jpg"
    if not os.path.exists(img_path):
        return jsonify({"reply": "No medicine photo found. Capture one first."})
    try:
        img = Image.open(img_path)
        model = genai.GenerativeModel('gemini-2.5-flash')
        prompt = "Identify this medicine package. Detail its medical uses and precautions simply."
        response = model.generate_content([prompt, img])
        return jsonify({"reply": response.text})
    except Exception as e:
        return jsonify({"reply": f"Failed to analyze image: {str(e)}"})

@app.route('/capture_photo', methods=['POST'])
def capture_photo():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        return jsonify({"success": False, "message": "Camera not accessible."})
    time.sleep(1)
    ret, frame = cap.read()
    if ret:
        cv2.imwrite("captured_photo.jpg", frame)
        cap.release()
        return jsonify({"success": True, "image_url": "/get_photo?t=" + str(time.time())})
    cap.release()
    return jsonify({"success": False, "message": "Failed to capture frame."})

@app.route('/detect_fall', methods=['POST'])
def detect_fall():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        return jsonify({"status": "error", "message": "Camera hardware busy."})
    fall_detected = False
    start_time = time.time()
    while time.time() - start_time < 5:
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        fgmask = fgbg.apply(gray)
        _, thresh = cv2.threshold(fgmask, 200, 255, cv2.THRESH_BINARY)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            if cv2.contourArea(contour) < 5000:
                continue
            x, y, w, h = cv2.boundingRect(contour)
            if w > h:
                fall_detected = True
                cv2.imwrite("fall_alert.jpg", frame)
                break
        if fall_detected:
            break
    cap.release()
    if fall_detected:
        alert_msg = "CRITICAL EMERGENCY: A fall has been detected!"
        whatsapp_alert_url = f"https://wa.me/919835171510?text={alert_msg.replace(' ', '%20')}"
        webbrowser.open_new_tab(whatsapp_alert_url)
        return jsonify({"status": "FALL_DETECTED", "message": "Emergency sent to family via WhatsApp Web!", "image_url": "/get_fall_photo"})
    return jsonify({"status": "SAFE", "message": "Routine check completed. No falls detected."})

@app.route('/get_photo')
def get_photo():
    return send_file("captured_photo.jpg", mimetype='image/jpeg')

@app.route('/get_fall_photo')
def get_fall_photo():
    if os.path.exists("fall_alert.jpg"):
        return send_file("fall_alert.jpg", mimetype='image/jpeg')
    return "No image available", 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)