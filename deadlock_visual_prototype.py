# Experimental screen-template prototype; not verified in Deadlock.
# Requires opencv-python, mss and numpy. Captures the primary display.
# Focus Deadlock: F10/F11 freeze a frame for parry/deny cues; Enter confirms.
# If the selector is not focused, Alt+Shift+Tab to it; drag a box, Enter, or c to cancel.
# Samples are lost on exit. Real attack and soul detection are unverified and may misfire.
# PowerShell: & "$env:USERPROFILE\Documents\Skydive\deadlock-venv\Scripts\python.exe" "$env:USERPROFILE\Documents\Skydive\deadlock_visual_prototype.py"
# F8 arms/disarms; F9 exits. Starts disarmed; focus loss disarms.
# Uses default F for parry and left-click for deny. Test in a sandbox.
"""Experimental visual-only Deadlock prototype. Not verified; may misfire."""
import ctypes
import time
from collections import deque
import cv2, mss, numpy as np
u = ctypes.windll.user32
u.GetForegroundWindow.restype = ctypes.c_void_p
u.GetWindowTextW.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int)
armed = False
templates = {}
previous = set()
last_parry = last_shot = 0.0
screen = mss.MSS()
frames = deque(maxlen=40)

def focused():
    title = ctypes.create_unicode_buffer(256)
    u.GetWindowTextW(u.GetForegroundWindow(), title, 256)
    return title.value.strip().lower() == "deadlock"

def snapshot():
    image = np.asarray(screen.grab(screen.monitors[1]))[:, :, :3]
    return cv2.resize(image, None, fx=0.5, fy=0.5)
def pick_frame():
    clip = list(frames)
    if not clip: return None
    name = "Pick frame: A/D or arrows, Enter; C cancels"
    cv2.namedWindow(name, cv2.WINDOW_AUTOSIZE)
    cv2.setWindowProperty(name, cv2.WND_PROP_TOPMOST, 1)
    i = len(clip) - 1
    while True:
        view = clip[i].copy()
        cv2.putText(view, f"{i+1}/{len(clip)}: A/D then Enter; C cancels", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.imshow(name, view)
        k = cv2.waitKeyEx(0)
        if k in (ord("a"), 2424832): i = max(0, i - 1)
        elif k in (ord("d"), 2555904): i = min(len(clip) - 1, i + 1)
        elif k in (13, 32): break
        elif k in (27, ord("c")): cv2.destroyWindow(name); return None
    cv2.destroyWindow(name)
    return clip[i]

def choose(kind):
    frame = pick_frame()
    if frame is None: return
    cv2.namedWindow("Select " + kind, cv2.WINDOW_AUTOSIZE)
    cv2.setWindowProperty("Select " + kind, cv2.WND_PROP_TOPMOST, 1)
    x, y, w, h = cv2.selectROI("Select " + kind, frame, False, False)
    cv2.destroyAllWindows()
    if w > 5 and h > 5:
        templates[kind] = frame[y:y+h, x:x+w].copy()
        print(kind, "template set", flush=True)
def match(frame, kind):
    t = templates.get(kind)
    if t is None: return None
    if t.shape[0] > frame.shape[0] or t.shape[1] > frame.shape[1]: return None
    _, score, _, loc = cv2.minMaxLoc(cv2.matchTemplate(frame, t, cv2.TM_CCOEFF_NORMED))
    if score < 0.92: return None
    return (loc[0] + t.shape[1] // 2, loc[1] + t.shape[0] // 2)
import tkinter as tk
if __name__ == "__main__":
    state = {"running": True, "requested": None}
    root = tk.Tk()
    root.title("Deadlock Assist")
    root.resizable(False, False)
    root.attributes("-topmost", True)
    root.protocol("WM_DELETE_WINDOW", lambda: state.update(running=False))
    tk.Label(root, text="Experimental visual assist", font=("Segoe UI", 12, "bold")).pack(padx=24, pady=(14, 4))
    status = tk.Label(root, text="OFF", font=("Segoe UI", 11, "bold"))
    status.pack(pady=4)
    toggle = tk.Button(root, text="Turn on", width=20, command=lambda: state.update(requested=not armed))
    toggle.pack(pady=6)
    samples = tk.Label(root, text="No samples")
    samples.pack(pady=3)
    tk.Label(root, text="F8 toggle  |  F9 exit\nF10 parry sample  |  F11 deny sample\nFocus loss disarms", justify="center").pack(padx=24, pady=(4, 12))
    was_focused = False
    while state["running"]:
        root.update()
        if not state["running"]: break
        keys = {k for k in (0x79, 0x7A, 0x77, 0x78) if u.GetAsyncKeyState(k) & 0x8000}
        new = keys - previous
        previous = keys
        game = focused()
        if was_focused and not game: armed = False
        was_focused = game
        if state["requested"] is not None:
            armed = state["requested"]
            state["requested"] = None
        if 0x78 in new: break
        if game and 0x77 in new: armed = not armed
        status.config(text=("ON - Deadlock focused" if armed and game else "READY - focus Deadlock" if armed else "OFF"), fg=("green" if armed else "gray"))
        toggle.config(text="Turn off" if armed else "Turn on")
        samples.config(text="Samples: " + (", ".join(templates) if templates else "none"))
        if not game: frames.clear(); time.sleep(0.05); continue
        if 0x79 in new or 0x7A in new: armed = False; status.config(text="SELECTING - assist off", fg="gray"); toggle.config(text="Turn on"); root.update(); choose("parry" if 0x79 in new else "deny"); continue
        frame = snapshot()
        frames.append(frame)
        if not armed: time.sleep(0.05); continue
        now = time.monotonic()
        p = match(frame, "parry")
        if p and now - last_parry > 6 and focused():
            u.keybd_event(0x46, 0, 0, 0)
            u.keybd_event(0x46, 0, 2, 0)
            last_parry = now
        d = match(frame, "deny")
        if d and now - last_shot > 0.5 and focused():
            dx = d[0] - frame.shape[1] // 2
            dy = d[1] - frame.shape[0] // 2
            if abs(dx) < 5 and abs(dy) < 5:
                u.mouse_event(2, 0, 0, 0, 0)
                u.mouse_event(4, 0, 0, 0, 0)
                last_shot = now
            elif -100 < dx < 100 and -100 < dy < 100:
                u.mouse_event(1, int(np.clip(dx, -20, 20)), int(np.clip(dy, -20, 20)), 0, 0)
        time.sleep(0.03)
    root.destroy()
    screen.close()