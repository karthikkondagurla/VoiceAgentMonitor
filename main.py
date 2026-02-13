import speech_recognition as sr
import pyttsx3
import cv2
import numpy as np
import pytesseract
import pyautogui
import pygetwindow as gw
import keyboard
import time
import sys
import logging
import threading
from PIL import ImageGrab

import json
import os

# Load configuration
def get_config_path():
    """Returns the path to config.json, handling PyInstaller/frozen execution."""
    if getattr(sys, 'frozen', False):
        # If run as an exe, look in the same directory as the exe
        application_path = os.path.dirname(sys.executable)
    else:
        # If run as a script, look in the script directory
        application_path = os.path.dirname(os.path.abspath(__file__))
    
    return os.path.join(application_path, 'config.json')

try:
    config_path = get_config_path()
    with open(config_path, 'r') as f:
        CONFIG = json.load(f)
    logging.info(f"Loaded config from {config_path}")
except Exception as e:
    logging.error(f"Failed to load config.json: {e}")
    # Fallback defaults
    CONFIG = {
        "keywords": ["permission", "agent needs", "approve"],
        "offsets": {"approve": {"x": 100, "y": 50}, "deny": {"x": 200, "y": 50}},
        "wake_word": "hey assistant",
        "monitoring_interval": 2,
        "confidence_threshold": 60,
        "motion_threshold": 100000 
    }

# Global variable for previous screenshot (for motion detection)
PREV_GRAY_IMG = None

# Initialize speech engine
engine = pyttsx3.init()

def speak(text):
    """Speaks the given text."""
    try:
        print(f"Agent: {text}")
        logging.info(f"Agent spoke: {text}")
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        logging.error(f"Speech error: {e}")

def listen_command(timeout=5, phrase_time_limit=5, prompt=None):
    """Listens for audio input and returns the recognized text."""
    r = sr.Recognizer()
    with sr.Microphone() as source:
        if prompt:
            speak(prompt)
        
        print("Listening...")
        # Only log 'Listening' if it's an active interaction to avoid spam
        if prompt:
            logging.info("Listening for command...")
            
        r.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = r.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            # print("Recognizing...") 
            command = r.recognize_google(audio).lower()
            print(f"User: {command}")
            logging.info(f"User said: {command}")
            return command
        except sr.WaitTimeoutError:
            # logging.debug("Listening timed out.")
            return ""
        except sr.UnknownValueError:
            # logging.debug("Could not understand audio.")
            return ""
        except sr.RequestError as e:
            msg = f"Speech service error: {e}"
            logging.error(msg)
            speak("Speech service down.")
            return ""
        except Exception as e:
            logging.error(f"Unexpected listen error: {e}")
            return ""

def detect_permission(window):
    """Scans the window for permission keywords using OCR with motion detection."""
    global PREV_GRAY_IMG
    
    if not window:
        return False, None
    
    try:
        # Capture the window region
        bbox = (window.left, window.top, window.left + window.width, window.top + window.height)
        screenshot = ImageGrab.grab(bbox=bbox)
        
        # Convert to grayscale
        gray = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2GRAY)
        
        # Motion Detection: Compare with previous frame
        if PREV_GRAY_IMG is not None:
            # Ensure same size
            if gray.shape == PREV_GRAY_IMG.shape:
                score, _ = cv2.decolor(gray) # Not needed, we have gray
                # Simple absolute difference
                diff = cv2.absdiff(gray, PREV_GRAY_IMG)
                non_zero_count = np.count_nonzero(diff)
                
                # If change is small, skip OCR
                if non_zero_count < CONFIG.get("motion_threshold", 50000):
                    # logging.debug("Screen static, skipping OCR.")
                    return False, None
        
        # Update previous image
        PREV_GRAY_IMG = gray.copy()
        
        # Use pytesseract to get data
        data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT)
        
        keywords = CONFIG["keywords"]
        n_boxes = len(data['text'])
        
        found = False
        pos = None
        
        for i in range(n_boxes):
            text = data['text'][i].lower().strip()
            conf = int(data['conf'][i])
            
            if conf > CONFIG["confidence_threshold"]: 
                for keyword in keywords:
                    if keyword in text:
                        logging.info(f"Permission keyword '{keyword}' found at ({data['left'][i]}, {data['top'][i]}) with confidence {conf}")
                        print(f"Keyword '{keyword}' detected.")
                        found = True
                        pos = (data['left'][i], data['top'][i], data['width'][i], data['height'][i])
                        return True, pos
                        
        if not found:
            # logging.debug("No permission keywords detected.")
            pass
            
        return False, None
            
    except Exception as e:
        # Only log error if strictly necessary to avoid flooding
        if "tesseract" in str(e).lower():
             logging.error(f"OCR detection failed: {e}")
             print("OCR Error: Tesseract not found.")
        else:
             logging.error(f"OCR detection failed: {e}")
        return False, None

# Enable fail-safe
pyautogui.FAILSAFE = True

def approve(pos):
    """Clicks the approve button."""
    if pos:
        off_x = CONFIG["offsets"]["approve"]["x"]
        off_y = CONFIG["offsets"]["approve"]["y"]
        target_x = pos[0] + off_x
        target_y = pos[1] + off_y
        
        logging.info(f"Approving at ({target_x}, {target_y})")
        print(f"Approving at ({target_x}, {target_y})")
        pyautogui.click(target_x, target_y)

def deny(pos):
    """Clicks the deny button."""
    if pos:
        off_x = CONFIG["offsets"]["deny"]["x"]
        off_y = CONFIG["offsets"]["deny"]["y"]
        target_x = pos[0] + off_x
        target_y = pos[1] + off_y
        
        logging.info(f"Denying at ({target_x}, {target_y})")
        print(f"Denying at ({target_x}, {target_y})")
        pyautogui.click(target_x, target_y)

# Global flag to control monitoring
MONITORING = False
# Lock to prevent microphone conflict
MIC_LOCK = threading.Lock()

def toggle_monitoring():
    """Toggles the monitoring state."""
    global MONITORING
    MONITORING = not MONITORING
    state = "started" if MONITORING else "stopped"
    logging.info(f"Monitoring {state} via hotkey.")
    speak(f"Monitoring {state}.")

def monitor_loop_thread():
    """Background thread to monitor for permissions."""
    logging.info("Monitor thread started.")
    
    while True:
        if not MONITORING:
            time.sleep(1)
            continue
            
        try:
            # Poll interval from config
            time.sleep(CONFIG["monitoring_interval"])
            
            # Check if we can acquire the lock 
            if not MIC_LOCK.acquire(blocking=False):
                continue
                
            try:
                ag_window = find_antigravity_window()
                if ag_window:
                    found, pos = detect_permission(ag_window)
                    if found:
                        speak("Agent permission? Yes or no.")
                        
                        response = listen_command(timeout=5)
                        if "yes" in response or "approve" in response:
                            speak("Approving.")
                            approve(pos)
                            time.sleep(3)
                        elif "no" in response or "deny" in response:
                            speak("Denying.")
                            deny(pos)
                            time.sleep(3)
                        else:
                            speak("No valid response.")
                            
            finally:
                MIC_LOCK.release()
                        
        except Exception as e:
            logging.error(f"Error in monitor thread: {e}")
            time.sleep(5)

def main_loop():
    """Main daemon loop."""
    speak("Ready, F12 to start.")
    
    # Start the monitoring thread
    monitor_thread = threading.Thread(target=monitor_loop_thread, daemon=True)
    monitor_thread.start()
    
    # Setup hotkey
    keyboard.add_hotkey('f12', toggle_monitoring)
    
    global MONITORING
    wake_word = CONFIG["wake_word"]
    
    while True:
        # Check for quit command
        if keyboard.is_pressed('q'): 
            speak("Shutting down.")
            MONITORING = False
            break
            
        # Listen for wake word / global commands
        if MIC_LOCK.acquire(blocking=False):
            try:
                # Continuous listen with short timeout
                command = listen_command(timeout=1, phrase_time_limit=3)
                
                if command:
                    if wake_word in command:
                        speak("Yes?")
                        # Listen for next command specifically
                        cmd = listen_command(timeout=5, phrase_time_limit=5)
                        
                        if "start monitor" in cmd:
                             if not MONITORING:
                                 toggle_monitoring()
                             else:
                                 speak("Already monitoring.")
                        elif "stop" in cmd:
                             if MONITORING:
                                 toggle_monitoring()
                             else:
                                 speak("Monitoring is off.")
                        elif "exit" in cmd:
                             speak("Exiting.")
                             MONITORING = False
                             sys.exit(0)
                        else:
                             # speak("I didn't catch that.")
                             pass
                             
                    # Also support direct commands without wake word if they are distinct?
                    # The user requested "Wake 'hey assistant'". 
                    # So maybe we should ONLY respond if wake word is heard first?
                    # Or if the command includes the wake word e.g. "hey assistant start monitor"
                    
                    elif "start monitor" in command:
                        if not MONITORING: toggle_monitoring()
                    elif "stop" in command:
                        if MONITORING: toggle_monitoring()
                    elif "exit" in command:
                        speak("Exiting.")
                        sys.exit(0)

            except Exception as e:
                pass
            finally:
                MIC_LOCK.release()
        
        time.sleep(0.1)

if __name__ == "__main__":
    try:
        main_loop()
    except KeyboardInterrupt:
        speak("Interrupted. Exiting.")
        sys.exit(0)
    except pyautogui.FailSafeException:
        speak("Fail-safe triggered from mouse corner.")
        sys.exit(1)
