# LensDesk 3.1 for Windows

1. Install 64-bit Python 3.11 or 3.12 with Tk and the Python launcher from https://www.python.org/downloads/windows/
2. Extract the entire ZIP to a writable folder. Double-click Start.bat. Allow several minutes and internet access for the first dependency installation. The launcher uses a private .lensdesk-win in this folder.
3. Press Start camera. If the preview fails, close apps using the webcam, allow desktop camera access in Windows Settings, and try camera 1 instead of 0.

Manual setup from Command Prompt in the extracted folder (change 3.11 to 3.12 if needed)

    py -3.11 -m venv .lensdesk-win
    .lensdesk-win\Scripts\python.exe -m pip install -r requirements.txt
    .lensdesk-win\Scripts\python.exe -m unittest -v
    .lensdesk-win\Scripts\python.exe app.py

## Fixes in 3.1

Desktop → Slides or Media → Test key in 5s works even with the camera off. It disarms gesture control. For Slides, switch to your running slideshow during the countdown. Right Arrow goes to the foreground window. For Media, first load a track in a player that accepts Windows media keys. Test toggles playback once. Esc cancels the countdown. If the test fails, try the equivalent physical key in the target app. Windows accepting a key does not guarantee that a player responds.

Start camera, choose a profile and enable control again. Switching profiles disarms it. For Slides, Alt+Tab to the presentation. Hold just your index finger up for 0.65 s for Next or index and middle for Previous. Relax between commands. For Media hold a thumb-index pinch for 0.65 s to toggle play/pause. Move the whole hand up or down with two fingers extended for volume. In either mode swipe an open palm horizontally about a fifth of the frame within 0.8 s and lower it between swipes. Keep Mirror on. After 60 seconds without a hand, re-enable Slides or Media. Pointer still stops after two seconds. Press Esc to disarm before changing apps.

## New in 3.0

**Studio.** Drag brightness and contrast to tune the image. Grid and Edges guide appear only in preview. The Edges filter, in contrast, is saved. Portrait blurs the estimated background, Low light boosts local contrast and Sketch produces a pencil effect. Portrait can miss edges and is unsuitable for hiding private details. Select Natural for the lowest processing cost.

**Desktop.** The default Practice profile sends no Windows commands. Hold your index finger up with the other fingers folded, aim the cross inside the ring, then pinch your thumb and index finger for a moment. Return to pointing before the next click. Hits divided by detected clicks measures your aim. Missed gestures do not count here. Reset restarts the exercise.

- Select Pointer, choose Steady, Balanced or Fast smoothing, then Left, Right or Double click. Each accepted pinch sends the selected click. Two fingers scroll vertically.
- Select Slides for left/right open-palm swipes. Move more than a quarter of the frame, keeping the hand roughly level. Lower your hand briefly before another swipe.
- Select Media for a held pinch to toggle playback, two fingers vertically to change volume or open-palm swipes to change tracks. Your player needs to respond to Windows media keys.
- Preview the gesture response, then enable control and focus the target app. Esc, holding a fist, changing profiles or losing the hand for two seconds in Pointer or 60 seconds in Slides and Media stops control. Profiles isolate their actions. Review your click selection before enabling. Desktop control is for the primary screen.

**Air canvas.** Start the camera. Draw with an index finger, a pinch, or choose Mouse only and drag with a mouse. Mouse dragging also works in the gesture modes. Choose a pen, eraser, line, rectangle or ellipse, then set width and color. Hold your drawing gesture, move, then release by opening your palm. Paper and Slate replace the camera background. Undo and Redo store up to 30 changes, including Clear. Artwork stays in memory across mode changes until you exit. Save drawing PNG exports transparent strokes only. Photo saves the visible composite. Choose a contrasting ink on paper or slate.

## Check your laptop

After launching once, close LensDesk and double-click Run_tests.bat to run the automated checks. They use generated frames, simulated widgets and simulated Windows inputs. The tests verify code paths and scoring calculations. They cannot certify real-world recognition accuracy or driver behavior.

1. Start the camera. Check the preview, save a photo and open it from Open captures. Try a short recording and reopen it.
2. Choose Hands, then Start 100 trials. Show one front-facing hand in even light. Follow the requested gesture, then hold it steady. Point uses the index finger. Pinch touches thumb to index. Two fingers uses index and middle. Spread all fingers for Palm and curl them for Fist.
3. Each prompt allows 1.6 seconds to prepare, then about 0.8 seconds to score. A prompt passes when the expected label is detected in a strict majority of at least three sampled frames. Missing hands and insufficient frames count against the score. End and show score displays results per gesture. A complete run takes roughly four minutes. Repeat under different conditions. This is a prompted session score, not a guarantee of future performance or false activation rate.
4. Try Desktop practice separately. For jitter choose Steady. If the camera lags, use Natural and disable Landmarks. Try air drawing and verify the saved PNG. Use a blank document to test actual desktop clicks and Esc before relying on the controls.

## Quick tour

- Studio captures filtered JPGs and silent MJPEG AVI files. Record continues across modes until stopped. Stop recording before closing. AVI files can be large. Face blur can miss faces. Inspect your files before sharing.
- Hands shows one hand at a time. Face your palm toward the camera and keep fingers upright, with the whole hand visible. Try each gesture here first.
- Air canvas draws with one extended index finger. Open palm lifts the pen. Photo saves the composite. Reset clears strokes.
- Desktop previews gestures until explicitly enabled. Keep Mirror on. Point to move on the primary display. Bring thumb and index tips together for a single click, then point again before another click. Move two extended fingers up/down to scroll. Select Slides to swipe an open palm horizontally for arrow keys in the focused app. Practice on an empty desktop. Hold a fist for half a second, press Esc, switch modes or stop the camera to disarm. Recognition can make mistakes. Avoid sensitive apps. Pointer disarms after two seconds without a hand. Slides and Media disarm after 60 seconds.
- Blink counter estimates brief eye closures. Squat counter uses side-view knee angles. Start standing and keep your full leg in frame. These are approximate counters for casual use.
- Motion highlights changes between consecutive frames. Lower the threshold to detect less movement. Lighting changes can trigger it. Automatic photos require opting in each time you select this mode. Capture only where permitted.
- QR reader displays the most recent decoded text and never opens links. Copy result copies the full text. Reset clears the result.

Frames are processed locally. Open captures shows %USERPROFILE%\LensDesk\Captures. Stop camera releases the webcam. Tests use generated inputs and temporary files. They do not operate the webcam or Windows pointer.

If the first setup fails, check the Python version and internet connection. Extract to a fresh short path like C:\LensDesk and try again. If a DLL fails to load, check the Microsoft Visual C++ x64 runtime. Use Natural and disable Landmarks for a cleaner capture.

## Version 2 • Speech studio

Use a fresh folder for this release. Your original captures stay in your user folder. Existing Python 3.12 x64 works. The camera can stay off while transcribing.

1. Open Speech studio in the header. Choose a spoken language or Auto, a model and Original or English translation. Try English and Tiny first. For Hindi or Gujarati try the specific language and Small if Tiny misses words. Larger models need more time, memory and download space. Translation and recognition are estimates. Review before sharing.
2. Choose Start microphone or Import media (such as MP3, WAV or MP4 with an audio track). First use installs dependencies via pip and downloads the selected multilingual Whisper model from Hugging Face. Wait for Listening before speaking. Audio processing runs on your CPU. The model is cached for later use. Obtain permission before recording others.
3. Use the default Windows input device. Speak clearly, pausing after each sentence. Text appears in phrases, with a processing delay. Stop ends the session after the current operation. Closing the speech window also requests Stop. Save before quitting LensDesk. Imported files keep their own timeline. Live timestamps start when listening begins, independently of any video.
4. Copy text or save UTF-8 TXT or SRT subtitles. Reopen the panel to retrieve the last transcript before starting another. Speech audio is not saved. Camera AVI recordings are still silent. For a live recording, subtitles may need alignment in a video editor.
5. For commands, start the camera first. Choose English and Original, check the commands box and start the mic. Speak one standalone phrase at a time. Available phrases are "take photo", "start recording", "stop recording" and "stop camera". A spoken photo is instant. Voice controls turn off on Stop. Recorded sound nearby can trigger commands. File imports and translation never trigger them. Stop camera does not stop the microphone. Use Stop in Speech studio.

## New capture controls

Choose a zoom factor before using a mode. Changing zoom resets tracking, counters and motion snapshots. Select a delay or Burst x5 and press Photo. Cancel timer interrupts remaining shots. Timestamp prints local time onto captures. For paper, turn off Mirror, select Studio and use Document for a high-contrast black and white image. It does not extract text.

## Speech troubleshooting

- Check Windows microphone permission for desktop apps and the default input. Close apps using the microphone exclusively. If audio is quiet, increase input level.
- If packages fail to install, close the app and run the following in Command Prompt in the extracted folder, after the first Start.bat run.

      .lensdesk-win\Scripts\python.exe -m pip install -r speech-requirements.txt

- Restart Start.bat. For a model download error, confirm that Hugging Face downloads are available. If speech falls behind, use Tiny or import the file instead.
- The launcher does not require speech downloads to use the camera. No cloud transcription service or API key is used.
