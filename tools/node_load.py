# -*- coding: utf-8 -*-
import time, threading, urllib.request, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

URL = 'http://127.0.0.1:30089/'
DURATION = 420
WORKERS = 150
stop = time.time() + DURATION
ok = 0
err = 0
lock = threading.Lock()
lat_sum = 0.0

def worker():
    global ok, err, lat_sum
    while time.time() < stop:
        t0 = time.time()
        try:
            with urllib.request.urlopen(URL, timeout=15) as r:
                r.read()
            dt = time.time() - t0
            with lock:
                ok += 1
                lat_sum += dt
        except Exception:
            with lock:
                err += 1

ths = [threading.Thread(target=worker, daemon=True) for _ in range(WORKERS)]
t_start = time.time()
for t in ths:
    t.start()
for t in ths:
    t.join()
el = time.time() - t_start
print('requests_ok=%d errors=%d elapsed=%.1fs rps=%.1f avg_latency_ms=%.1f' % (ok, err, el, ok / el, (lat_sum / ok * 1000) if ok else 0))
