"""The race's shot of the last film, cut from the Marine Drive film, with its caption: python3 tools/film_marine.py -> work/film/final-marine.mp4"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import subprocess
D = 'work/film/'; F = ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc', 60, index=0); im = Image.new('RGBA', (1920, 1080)); sh = Image.new('L', (1920, 1080)); T = 'Marine Drive, the race'
ImageDraw.Draw(sh).text((84, 1002), T, 205, F, 'ld'); sh = sh.filter(ImageFilter.GaussianBlur(9)); im.paste((0, 0, 0, 255), mask=sh); im.putalpha(sh); top = Image.new('RGBA', im.size); ImageDraw.Draw(top).text((84, 1000), T, (255, 246, 230, 255), F, 'ld'); im.alpha_composite(top); im.save(D + 'marine-cap.png')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', '../bike/work/clip/plates.mp4', '-loop', '1', '-framerate', '60', '-t', '3.7', '-i', D + 'marine-cap.png', '-filter_complex', '[1:v]fade=in:st=0.2:d=0.28:alpha=1,fade=out:st=3.1:d=0.28:alpha=1[c];[0:v][c]overlay=0:0:format=auto,format=yuv420p[v]', '-map', '[v]', '-frames:v', '219', '-r', '60', '-an', '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', D + 'final-marine.mp4'], check=True)
