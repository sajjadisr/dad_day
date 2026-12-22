#!/usr/bin/env python3
"""Make the four videos in docs/assets from the original recording: python3 tools/encode_video.py /path/original.mp4
Needs ffmpeg with libsvtav1 and libx264 (set FFMPEG=... if it is not on PATH). Encoder versions affect the exact bytes."""
import os, subprocess as sp, sys, tempfile
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); FF = os.environ.get('FFMPEG', 'ffmpeg'); SRC = sys.argv[1]
AV1 = ['-c:v', 'libsvtav1', '-svtav1-params', 'tune=0']; H264 = ['-c:v', 'libx264', '-pix_fmt', 'yuv420p']
SMALL = ['-vf', 'scale=854:480:flags=lanczos']; COPY = ['-c:a', 'copy']; LOW = ['-c:a', 'aac', '-b:a', '80k']
FILES = {  # name: (video arguments, audio arguments)
    'video-av1.mp4': (AV1 + ['-preset', '5', '-crf', '36', '-g', '150', '-pix_fmt', 'yuv420p'], COPY),
    'video.mp4': (H264 + ['-preset', 'slower', '-crf', '25', '-profile:v', 'high', '-level', '3.1'], COPY),
    'video-lite-av1.mp4': (SMALL + AV1 + ['-preset', '4', '-crf', '44', '-g', '300', '-pix_fmt', 'yuv420p10le'], LOW),
    'video-lite.mp4': (SMALL + H264 + ['-preset', 'veryslow', '-crf', '28', '-profile:v', 'main', '-level', '3.0'], LOW),
}
def ff(*a): sp.run([FF, '-nostdin', '-v', 'error', '-y', *a], check=True)
with tempfile.TemporaryDirectory() as tmp:
    for name, (video, audio) in FILES.items():
        ff('-i', SRC, '-an', *video, f'{tmp}/{name}')
        ff('-i', f'{tmp}/{name}', '-i', SRC, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', *audio, '-map_metadata', '-1', '-movflags', '+faststart', f'{ROOT}/docs/assets/{name}')
        print(name, os.path.getsize(f'{ROOT}/docs/assets/{name}'), 'B', flush=True)
