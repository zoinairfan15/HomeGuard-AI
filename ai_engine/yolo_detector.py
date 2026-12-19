
from ultralytics import YOLO
import torch
import torch.nn
import cv2

# Fix for PyTorch 2.6+ compatibility
torch.serialization.add_safe_globals([
    torch.nn.modules.container.Sequential,
    torch.nn.modules.conv.Conv2d,
    torch.nn.modules.batchnorm.BatchNorm2d,
    torch.nn.modules.activation.SiLU,
    torch.nn.modules.pooling.MaxPool2d,
    torch.nn.modules.upsampling.Upsample,
    torch.nn.modules.linear.Linear,
])

# Patch torch.load to use weights_only=False
original_load = torch.load
def patched_load(*args, **kwargs):
    kwargs['weights_only'] = False
    return original_load(*args, **kwargs)
torch.load = patched_load

# Now load YOLO model
model = YOLO("yolov8n.pt")


def detect_persons(frame):
    """Detect persons in frame using YOLOv8."""
    small_frame = cv2.resize(frame, (320, 240))
    results = model(small_frame, classes=[0], verbose=False, imgsz=320)
    boxes = []
    h_scale = frame.shape[0] / 240
    w_scale = frame.shape[1] / 320
    for r in results:
        for box in r.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            x1 = int(x1 * w_scale)
            y1 = int(y1 * h_scale)
            x2 = int(x2 * w_scale)
            y2 = int(y2 * h_scale)
            conf = float(box.conf[0])
            if conf > 0.5:
                boxes.append((x1, y1, x2, y2, conf))
    return boxes


def draw_boxes(frame, boxes, labels):
    """Draw bounding boxes and labels on frame.
    green = recognised member, red = INTRUDER, yellow = could not tell."""
    NOT_A_MEMBER = ("INTRUDER",)
    UNSURE = ("NO CLEAR FACE", "NO MEMBERS", "UNVERIFIED", "Unknown")
    for i, (x1, y1, x2, y2, conf) in enumerate(boxes):
        label = labels[i] if i < len(labels) else "Unknown"
        if label in NOT_A_MEMBER:
            color = (0, 0, 255)
        elif label in UNSURE:
            color = (0, 215, 255)
        else:
            color = (0, 255, 0)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, label, (x1, max(15, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    return frame
