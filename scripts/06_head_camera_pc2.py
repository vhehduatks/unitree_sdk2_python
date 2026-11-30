"""Head camera (RealSense D435i) capture -- RUN ON THE ROBOT'S PC2 (Jetson), not the research PC.

The SDK has no G1 camera client (VideoClient is Go2/B2 only), so open the
RealSense directly on PC2:

  ssh unitree@192.168.123.164
  pip install pyrealsense2 opencv-python
  python3 06_head_camera_pc2.py --frames 30 --out head_cam

Saves color JPGs and prints the depth (m) at the image centre.
If participants are recorded, the IRB consent must cover capture and storage.
"""
import argparse
import os

import cv2
import numpy as np
import pyrealsense2 as rs


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--frames", type=int, default=1)
    p.add_argument("--out", default="head_cam")
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--height", type=int, default=480)
    args = p.parse_args()
    os.makedirs(args.out, exist_ok=True)

    pipe, cfg = rs.pipeline(), rs.config()
    cfg.enable_stream(rs.stream.color, args.width, args.height, rs.format.bgr8, 30)
    cfg.enable_stream(rs.stream.depth, args.width, args.height, rs.format.z16, 30)
    pipe.start(cfg)
    align = rs.align(rs.stream.color)  # depth pixel (u,v) matches color pixel (u,v)
    try:
        for _ in range(15):            # let auto-exposure settle
            pipe.wait_for_frames()
        for i in range(args.frames):
            frames = align.process(pipe.wait_for_frames())
            color = np.asanyarray(frames.get_color_frame().get_data())
            d = frames.get_depth_frame().get_distance(args.width // 2, args.height // 2)
            path = os.path.join(args.out, f"frame_{i:04d}.jpg")
            cv2.imwrite(path, color)
            print(f"{path}  center distance: {d:.3f} m")
    finally:
        pipe.stop()


if __name__ == "__main__":
    main()
