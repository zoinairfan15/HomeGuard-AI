from ultralytics import YOLO
import cv2

model = YOLO("yolov8n.pt")   # Downloads automatically on first run


def detect_persons(frame):
    """
    Run YOLOv8 on a frame. Returns list of bounding boxes for detected persons.
    Each box: (x1, y1, x2, y2, confidence)
    """
    results = model(frame, classes=[0], verbose=False)  # class 0 = person
    boxes = []
    for r in results:
        for box in r.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            conf = float(box.conf[0])
            if conf > 0.5:
                boxes.append((x1, y1, x2, y2, conf))
    return boxes


def draw_boxes(frame, boxes, labels):
    """Draw bounding boxes and labels on frame."""
    for i, (x1, y1, x2, y2, conf) in enumerate(boxes):
        label = labels[i] if i < len(labels) else "Unknown"
        color = (0, 255, 0) if label != "INTRUDER" else (0, 0, 255)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, f"{label} ({conf:.2f})", (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    return frame
