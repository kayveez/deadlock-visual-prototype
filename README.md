# deadlock-visual-prototype
Experimental visual-only Deadlock assist prototype; unfinished and unverified.

Requires Windows and Python with opencv-python, mss, and numpy. Run `python deadlock_visual_prototype.py`.

F8 arms or disarms the assist; F9 exits. F10 and F11 capture parry and deny templates. Select a region and press Enter. Samples are lost on exit.

The prototype captures the primary display. Detection is unverified and may misfire. Sound-triggered parry is not implemented.
