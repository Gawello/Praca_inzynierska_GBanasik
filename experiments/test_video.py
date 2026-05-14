"""Sprawdzenie czy plik wideo otwiera sie OpenCV (uzywane do testow z nagran z fabryk)."""
import cv2
import sys

video_path = "/mnt/c/Users/Banas/Videos/Inzynierka/film_test_3.mp4"

print(f"Testing video source: {video_path}")

cap = cv2.VideoCapture(video_path)

if not cap.isOpened():
    print("ERROR: Cannot open video file!")
    sys.exit(1)

width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
fps = int(cap.get(cv2.CAP_PROP_FPS))
frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

print("OK: Video opened.")
print(f"  Resolution: {width}x{height}")
print(f"  FPS: {fps}")
print(f"  Total frames: {frame_count}")
print(f"  Duration: {frame_count/fps:.2f} seconds")

ret, frame = cap.read()
if ret:
    print("OK: Frame read.")
    print(f"  Frame shape: {frame.shape}")
    print("SUCCESS: Video file is readable by OpenCV")
else:
    print("ERROR: Cannot read frames from video")
    sys.exit(1)

cap.release()
