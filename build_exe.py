import PyInstaller.__main__
import os

# Define the build config
script_name = "main.py"
app_name = "VoiceAgentMonitor"
icon_path = "" # Add icon if available, else skip

# Tesseract Handling:
# PyInstaller won't bundle the Tesseract binary automatically by default in a way that pytesseract finds it without config.
# We will assume the user has Tesseract installed on the target machine and in PATH.
# However, if we wanted to bundle 'tessdata', we could add it.
# For now, we follow the request: --onefile --windowed.

args = [
    script_name,
    '--name=%s' % app_name,
    '--onefile',
    '--windowed',
    '--clean',
    '--add-data=config.json;.' # Include config.json in the bundle
]

if icon_path and os.path.exists(icon_path):
    args.append('--icon=%s' % icon_path)

print(f"Building {app_name} with args: {args}")

# Run PyInstaller
PyInstaller.__main__.run(args)

print("Build complete. Check the 'dist' folder.")
