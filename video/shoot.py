"""Draw film frames in headless Chrome.  shoot.py stills 5 12.5 ... | shoot.py part START END OUT.mp4"""
import base64
import functools
import glob
import http.server
import os
import subprocess
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

H = Path(__file__).parent


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(H.parent)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    exe = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell")))[-1]
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe)
        g = b.new_page(viewport=dict(width=1920, height=1080))
        g.on("pageerror", lambda e: print("ERROR", e))
        g.goto(f"http://127.0.0.1:{s.server_port}/video/film.html")
        g.evaluate("window.ready")
        frame = lambda t, q=.95: base64.b64decode(g.evaluate(f"(async()=>{{await render({t});return cv.toDataURL('image/jpeg',{q})}})()").split(",")[1])
        if sys.argv[1] == "stills":
            (H / "build" / "stills").mkdir(exist_ok=True)
            for t in sys.argv[2:]:
                (H / "build" / "stills" / f"{float(t):06.2f}.jpg").write_bytes(frame(float(t)))
        else:
            a, z, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
            f = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "fast",
                                  "-crf", "16", "-pix_fmt", "yuv420p", "-r", "30", out], stdin=subprocess.PIPE)
            for i in range(a, z):
                f.stdin.write(frame(i / 30))
            f.stdin.close()
            f.wait()
        b.close()


main()
