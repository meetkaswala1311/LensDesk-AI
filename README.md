![LensDesk — Camera, gesture control and speech on Windows](docs/cover.svg)

**Turn your webcam into a slide remote, a drawing surface, or a hands-free mouse.** LensDesk runs on Windows and processes camera frames and speech on your computer. You can transcribe a recording without turning on the camera.

[Quick start](#quick-start) · [Gesture reference](#gesture-reference) · [Speech studio](#speech-studio) · [Full guide](docs/guide.md) · [Testing](#testing)

## Quick start

1. On Windows x64, install **Python 3.11 or 3.12** with Tcl/Tk and the Python launcher.
2. Choose **Code → Download ZIP** on GitHub and extract the folder.
3. Double-click **Start.bat**. The first run creates a virtual environment and downloads dependencies. Keep the terminal open.
4. Select **Start camera → Desktop → Practice**. Point at the circle, then pinch to score a hit. Practice keeps Windows input disabled.

For a presentation, select **Slides → Test key in 5s** and press **Alt+Tab** to focus your running slideshow. The test sends a single Right Arrow. Return to LensDesk, enable desktop control, and switch back to your slides. Press **Esc** to disarm.

## Gesture reference

| Profile | Gesture | Result |
| --- | --- | --- |
| Pointer | Point, then pinch | Move and click using the selected left, right or double click |
| Pointer | Move two raised fingers vertically | Scroll |
| Slides | Hold one finger up for 0.65 seconds | Next slide |
| Slides | Hold two fingers up for 0.65 seconds | Previous slide |
| Media | Hold a pinch for 0.65 seconds | Toggle playback |
| Media | Move two raised fingers up or down | Adjust volume |
| Slides or Media | Swipe an open palm left or right | Previous or next slide or track |
| Enabled profiles | Hold a fist or press Esc | Disable control |

Relax your hand between commands. Switching profiles disables control. Slides sends keys to the foreground application. Media requires a player that responds to Windows media keys.

## Camera tools

| Mode | What you can do |
| --- | --- |
| Studio | Capture photos and silent video with zoom, timers, burst shots, portrait blur and low-light enhancement. |
| Air canvas | Draw with your hand or mouse, edit shapes, undo strokes and export transparent PNGs. |
| Hands | Inspect gesture labels and run a guided 100-trial recognition check. |
| Motion | Highlight changing areas and optionally save snapshots. |
| QR reader | Decode and copy QR text without automatically opening links. |
| Blink and squat counters | Count estimated eye closures and squat repetitions from landmarks. |

## Speech studio

Open **Speech studio**, select **Tiny** for a first run, then start the microphone or import a media file. Choose original-language text or English translation. Export TXT or timed SRT subtitles. English, Hindi and Gujarati are among the language choices.

Speech is optional. The first use downloads dependencies and model weights. Microphone commands require a separate opt-in. Camera recordings are silent, and live transcript timestamps start when listening begins.

## Privacy and limitations

Photos and recordings are stored under `%USERPROFILE%\LensDesk\Captures`. Use **Open captures** to find them. Only record people with permission. Face and background blur can miss details. Check footage before sharing.

Performance varies with lighting, framing and hardware. The practice score measures pointer aim. The Hands check measures prompted gesture recognition during one session. Neither establishes a general accuracy guarantee.

## Testing

After setup, run **Run_tests.bat**. From Command Prompt you can also run

```bat
.lensdesk-win\Scripts\python.exe -m unittest -v
```

The suite uses generated frames, simulated Windows inputs and widget stand-ins. For real camera and player checks, follow the [device checklist](docs/guide.md#check-your-laptop).

## Inside LensDesk

| Files | Role |
| --- | --- |
| [app.py](app.py) · [workspace.py](workspace.py) | Tkinter interface, capture loop and mode controls |
| [vision.py](vision.py) · [creative.py](creative.py) | MediaPipe tracking, OpenCV filters and drawing |
| [controls.py](controls.py) · [remote.py](remote.py) | Gesture timing, profile routing and Windows input |
| [speech.py](speech.py) · [studio.py](studio.py) | Local Whisper transcription, translation and export |
