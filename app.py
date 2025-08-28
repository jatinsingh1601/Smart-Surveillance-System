from flask import Flask, render_template, Response
from imageai.Detection import ObjectDetection
import os
import cv2
import time
import datetime
from tgbot import send_telegram_alert
import threading

app = Flask(__name__)

# Global variables
detection_active = False
detector = None
video_capture = None
count = 0

def initialize_detector():
    global detector
    detector = ObjectDetection()
    detector.setModelTypeAsYOLOv3()
    detector.setModelPath(os.path.join("models", "yolov3.pt"))
    detector.loadModel()
    return detector

def get_frame():
    global video_capture
    if video_capture is None:
        video_capture = cv2.VideoCapture(0)
    return video_capture

def process_frame(frame, detector, custom_objects):
    global count
    
    detections = detector.detectObjectsFromImage(
        custom_objects=custom_objects,
        input_image=frame,
        minimum_percentage_probability=30
    )

    for detection in detections:
        name = detection["name"]
        probability = detection["percentage_probability"]
        box_points = detection["box_points"]

        cv2.rectangle(
            frame, 
            (box_points[0], box_points[1]), 
            (box_points[2], box_points[3]), 
            (255, 0, 0), 
            2
        )
        cv2.putText(
            frame, 
            f"{name}: {probability:.2f}%", 
            (box_points[0], box_points[1] - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 
            0.5, 
            (255, 0, 0), 
            2
        )

        if name == "person":
            count += 1
        else:
            count = 0

        if count >= 4:
            last_frame = frame.copy()
            cv2.imwrite("last_captured_image.jpg", last_frame)
            count = 0
        
        if count == 0 and os.path.exists("last_captured_image.jpg"):
            send_telegram_alert(
                "7467739875:AAGZrlxGpUfHEvC3KLtoTQmeuDd5-dL8qXI",
                "1066027949",
                "last_captured_image.jpg",
                caption=f"Suspicious activity detected! ({datetime.datetime.now():%Y-%m-%d %H:%M:%S})"
            )
            os.remove("last_captured_image.jpg")
    
    return frame

def generate_frames():
    global detection_active
    
    detector = initialize_detector()
    custom_objects = detector.CustomObjects(person=True, handbag=True, bottle=True)
    
    while True:
        ret, frame = get_frame().read()
        if not ret:
            break
            
        if detection_active:
            frame = process_frame(frame, detector, custom_objects)
            
        # Encode the frame as JPEG
        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()
        
        # Yield the frame in the correct format for MJPEG streaming
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        
        time.sleep(1/30)  # Limit frame rate

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/start_detection')
def start_detection():
    global detection_active
    detection_active = True
    return {'status': 'success'}

@app.route('/stop_detection')
def stop_detection():
    global detection_active
    detection_active = False
    return {'status': 'success'}

if __name__ == '__main__':
    app.run(debug=True, threaded=True)