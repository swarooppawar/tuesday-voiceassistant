# Tuesday - Virtual Assistant

Tuesday is a virtual voice assistant developed using Python.  
The assistant can perform various tasks using voice commands and automation features to improve user productivity and interaction.

---

## Features

- Voice command recognition
- Text-to-speech responses
- Open websites and applications
- Perform Google searches
- Answer user queries
- Automation support

---

## Technologies Used

- Python : Serves as the core programming language that ties together the voice assistant's wake-word loop, command parsing, and integrations.
- SpeechRecognition : Captures voice input and converts spoken audio into text (via recognize_google) so Tuesday can understand wake words and commands.
- pyttsx3 : Provides offline text-to-speech synthesis so the assistant can speak greetings, responses, and Wikipedia summaries aloud.
- pyaudio : Supplies the underlying microphone audio stream (sr.Microphone) that SpeechRecognition needs to record your voice.
- webbrowser : Opens websites (like Google, YouTube, LinkedIn, Instagram) and music links from musiclibrary in your default browser.
- OS module : Runs system-level commands (os.system) to launch local desktop applications such as Visual Studio Code.

---

## Project Objective

The main objective of this project is to create an intelligent desktop voice assistant capable of automating daily tasks and providing a smooth human-computer interaction experience.

---

## Future Improvements

- GUI Dashboard
- AI memory system
- Chat history
- Multi-language support
- Mobile integration
- Smart home automation
- AI agent workflow integration

---

## Installation

```bash
git clone https://github.com/swarooppawar/tuesday-virtualassistant.git
cd tuesday-virtualassistant
pip install -r requirements.txt
python main.py
```

---

## Author

Swaroop Pawar
AI & DS Engineering Student
