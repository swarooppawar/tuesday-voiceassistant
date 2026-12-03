# Tuesday - AI Voice Assistant

Tuesday is an AI-powered desktop voice assistant built with Python.
It listens for the wake word "Tuesday" and handles voice commands for web navigation, music playback, Wikipedia lookups, app launching, and natural conversations powered by the Gemini API.

---

## Features

- Wake-word & voice recognition: Listens continuously for "Tuesday" and processes spoken commands.
- Time-aware greetings & text-to-speech: Greets you based on the time of day and speaks responses aloud.
- Conversational AI (Gemini): Answers general and technical questions while preserving chat context, with automatic fallback across Gemini models if a model is overloaded.
- Wikipedia lookups: Searches and reads 2-sentence Wikipedia summaries (and acts as a backup for factual "who is" / "what is" queries).
- Websites & music playback: Opens Google, YouTube, LinkedIn, Instagram, and tracks from musiclibrary.py in your default browser.
- Desktop app launching & time checks: Tells the current time and opens local apps like Visual Studio Code.

---

## Technologies Used

- Python : Serves as the core programming language that ties together the voice assistant's wake-word loop, command parsing, and integrations.
- SpeechRecognition : Captures voice input and converts spoken audio into text (via recognize_google) so Tuesday can understand wake words and commands.
- Google GenAI (google-genai): Connects Tuesday to Gemini models with automatic fallback to lower and other available models for conversational AI responses.
- pyttsx3 : Provides offline text-to-speech synthesis so the assistant can speak greetings, responses, and Wikipedia summaries aloud.
- pyaudio : Supplies the underlying microphone audio stream (sr.Microphone) that SpeechRecognition needs to record your voice.
- webbrowser : Opens websites (like Google, YouTube, LinkedIn, Instagram) and music links from musiclibrary in your default browser.
- OS module : Runs system-level commands (os.system) to launch local desktop applications such as Visual Studio Code.

---

## Project Objective

The main objective of this project is to build a responsive, intelligent desktop voice assistant that combines local automation with conversational AI for a smooth human-computer interaction experience.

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
