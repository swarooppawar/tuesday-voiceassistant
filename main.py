# !apt-get update
# !apt-get install -y portaudio19-dev
# !pip install pyaudio
# !pip install SpeechRecognition pyaudio pyttsx3 setuptools

# Required packages:
# pip install SpeechRecognition pyaudio pyttsx3 setuptools

import speech_recognition as sr
import pyttsx3
import datetime
import webbrowser
import musiclibrary
import wikipedia
import os
import re
import subprocess
import time
import warnings
from bs4 import GuessedAtParserWarning
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

warnings.filterwarnings("ignore", category=GuessedAtParserWarning)

recognizer = sr.Recognizer()     # Use a single recognizer
engine = pyttsx3.init()     #Retrieves voices

def speak(text):        #Activating the speaker
    engine.say(text)    #Saying it out loud
    engine.runAndWait()   #Waiting for it to finish
    time.sleep(0.3)       #Prevent mic from catching speaker tail/echo

#Greeting Code
def wishme():
    hour = int(datetime.datetime.now().hour)    #Fetching current hour
    if hour>=0 and hour<12:
        speak("Good Morning")
    elif hour>=12 and hour<18:
        speak("Good Afternoon")
    else:
        speak("Good Evening")
    speak("I am Tuesday, How can I help you?")

# --- GEMINI API ---

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

PRIMARY_MODEL = "gemini-3.8-flash"
FAST_FALLBACK_MODEL = "gemini-3.5-flash-lite"
AI_SYSTEM_INSTRUCTION = """You are Tuesday, a friendly and intelligent desktop voice assistant.

Your personality:
- Friendly, natural and conversational.
- Keep answers short and easy to understand.
- Respond naturally to greetings and casual conversations.
- Explain technical questions in simple language.
- Do not use markdown formatting because your response will be converted into speech."""

AI_CONFIG = types.GenerateContentConfig(system_instruction=AI_SYSTEM_INSTRUCTION)
TRANSIENT_STATUS_CODES = {429, 500, 503, 504}
EXCLUDED_MODEL_KEYWORDS = ("tts", "image", "audio", "live", "embedding", "robotics", "computer-use", "aqa", "imagen", "veo")

client = (
    genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=12000))
    if api_key
    else None
)
active_model = PRIMARY_MODEL
chat = client.chats.create(model=active_model, config=AI_CONFIG) if client else None
_cached_models = None


def _is_transient_error(err):
    """Return True for temporary server/rate/timeout errors."""
    if isinstance(err, errors.APIError):
        return err.code in TRANSIENT_STATUS_CODES
    message = str(err).upper()
    return any(token in message for token in ("503", "429", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "TIMED OUT", "TIMEOUT"))


def _should_try_fallback(err):
    """Return True when another model should be tried (transient errors or 404)."""
    if isinstance(err, errors.APIError) and err.code == 404:
        return True
    return _is_transient_error(err)


def _model_sort_key(name):
    """Sort newer, stable Flash models before older/experimental ones."""
    lower = name.lower()
    match = re.search(r"gemini-(\d+)(?:\.(\d+))?", lower)
    major = int(match.group(1)) if match else 0
    minor = int(match.group(2) or 0) if match else 0
    is_flash = 1 if "flash" in lower else 0
    is_stable = 1 if ("exp" not in lower and "preview" not in lower) else 0
    is_not_lite = 1 if "lite" not in lower else 0
    return (-major, -minor, -is_flash, -is_stable, -is_not_lite, lower)


def _get_fallback_models(exclude_model):
    """Return fallback text-capable Gemini models, trying FAST_FALLBACK_MODEL first."""
    global _cached_models
    if not client:
        return []

    if _cached_models is None:
        discovered = []
        try:
            for model in client.models.list():
                name = (model.name or "").removeprefix("models/")
                actions = model.supported_actions or []
                lower_name = name.lower()
                if (
                    "gemini" not in lower_name
                    or "generateContent" not in actions
                    or any(bad in lower_name for bad in EXCLUDED_MODEL_KEYWORDS)
                ):
                    continue
                discovered.append(name)
        except Exception as e:
            print("Could not list fallback models:", e)
        discovered.sort(key=_model_sort_key)
        _cached_models = discovered

    ordered = []
    if FAST_FALLBACK_MODEL != exclude_model:
        ordered.append(FAST_FALLBACK_MODEL)
    for name in _cached_models:
        if name != exclude_model and name not in ordered:
            ordered.append(name)
    return ordered


def _iter_fallback_models(exclude_model):
    """Yield fallback models lazily, starting with FAST_FALLBACK_MODEL before querying models.list()."""
    seen = {exclude_model}
    if FAST_FALLBACK_MODEL not in seen:
        seen.add(FAST_FALLBACK_MODEL)
        yield FAST_FALLBACK_MODEL
    for name in _get_fallback_models(exclude_model):
        if name not in seen:
            seen.add(name)
            yield name


def _wikipedia_backup(question):
    """Try a quick Wikipedia lookup for factual questions when AI models are busy."""
    cleaned = re.sub(r"^(?:who is|who was|what is|what are|tell me about)\s+", "", question.strip(), flags=re.IGNORECASE)
    if cleaned == question.strip() or not cleaned:
        return None
    try:
        return wikipedia.summary(cleaned, sentences=2, auto_suggest=False)
    except wikipedia.exceptions.PageError:
        try:
            return wikipedia.summary(cleaned, sentences=2, auto_suggest=True)
        except Exception:
            return None
    except Exception:
        return None


def ask_ai(question):
    global active_model, chat

    if not client or not chat:
        msg = "Gemini API key is not set. Please export GEMINI_API_KEY or add it to a .env file."
        print("Tuesday:", msg)
        speak(msg)
        return

    print("Thinking...")
    try:
        try:
            response = chat.send_message(question)
        except Exception as primary_err:
            if not _should_try_fallback(primary_err):
                raise

            print(f"Model '{active_model}' unavailable; trying fallback...")
            history = chat.get_history(curated=True)
            response = None
            last_fallback_err = primary_err

            for index, fallback_model in enumerate(_iter_fallback_models(active_model)):
                if index >= 3:
                    break
                try:
                    fallback_chat = client.chats.create(
                        model=fallback_model,
                        config=AI_CONFIG,
                        history=history,
                    )
                    response = fallback_chat.send_message(question)
                    chat = fallback_chat
                    active_model = fallback_model
                    print(f"Switched AI model to '{active_model}'.")
                    break
                except Exception as fallback_err:
                    last_fallback_err = fallback_err
                    print(f"Fallback '{fallback_model}' failed: {fallback_err}")

            if response is None:
                raise last_fallback_err

        answer = (response.text or "").strip()
        if not answer:
            answer = "I received an empty response. Could you please rephrase that?"
        print("Tuesday:", answer)
        speak(answer)

    except Exception as e:
        print("AI Error:", e)
        wiki_answer = _wikipedia_backup(question)
        if wiki_answer:
            print("Tuesday (Wikipedia):", wiki_answer)
            speak(wiki_answer)
        else:
            speak("Sorry, my AI brain is temporarily busy. Please try again in a moment.")




def processCommand(c):
    print("Command received:", c)

    command = c.lower().strip()

    # Website commands
    if "open google" in command:
        speak("Opening Google")
        webbrowser.open("https://www.google.com")
        return

    elif "open youtube" in command:
        speak("Opening YouTube")
        webbrowser.open("https://www.youtube.com")
        return

    elif "open linkedin" in command:
        speak("Opening LinkedIn")
        webbrowser.open("https://www.linkedin.com")
        return

    elif "open instagram" in command:
        speak("Opening Instagram")
        webbrowser.open("https://www.instagram.com")
        return

    # Music commands
    elif command.startswith("play"):
        song = command.replace("play", "", 1).strip()
        song = song.replace(" ", "")

        if song in musiclibrary.music:
            link = musiclibrary.music[song]
            speak(f"Playing {song}")
            webbrowser.open(link)
        else:
            speak(f"Sorry, I couldn't find {song} in my music library")
        return

    # Time command
    elif "the time" in command or "what time is it" in command:
        current_time = datetime.datetime.now().strftime("%I:%M %p")
        speak(f"The current time is {current_time}")
        return

    # Wikipedia command
    elif "wikipedia" in command:
        speak("Searching Wikipedia")

        query = re.sub(
            r"\b(?:search|wikipedia|on|about|for|tell me|who is|what is)\b",
            "",
            command,
        ).strip()

        if not query:
            speak("Please tell me what you want to search on Wikipedia.")
            return

        try:
            results = wikipedia.summary(query, sentences=2)
            speak("According to Wikipedia")
            speak(results)
        except wikipedia.exceptions.DisambiguationError as e:
            speak(f"There are multiple results for {query}. Please be more specific.")
            print(f"Disambiguation options: {e.options[:5]}")
        except wikipedia.exceptions.PageError:
            speak(f"Sorry, I couldn't find a Wikipedia page for {query}.")
        except Exception as e:
            speak("Sorry, I couldn't search Wikipedia right now.")
            print(f"Wikipedia error: {e}")
        return

    # VS Code command
    elif "open vs code" in command:
        candidate_paths = [
            "/Users/swarooppawar/Downloads/Visual Studio Code.app",
            "/Applications/Visual Studio Code.app",
        ]
        codepath = next((p for p in candidate_paths if os.path.exists(p)), None)
        if codepath:
            subprocess.run(["open", codepath], check=False)
            speak("Opening Visual Studio Code")
        else:
            speak("Sorry, I could not find Visual Studio Code on this Mac.")
        return

    # AI fallback for all other questions
    else:
        ask_ai(c)


# def processCommand(c):
#     print("Command received:", c)
#     # Example: open Google if user says "open google"
#     if "open google" in c.lower():
#         speak("Opening Google")
#         webbrowser.open("https://www.google.com")

#     elif "open youtube" in c.lower():
#         speak("Opening Youtube")
#         webbrowser.open("https://www.youtube.com")

#     elif "open Linkedin" in c.lower():
#         speak("Opening Linkedin")
#         webbrowser.open("https://www.linkedin.com")
    
#     elif "open instagram" in c.lower():
#         speak("Opening Instagram")
#         webbrowser.open("https://www.instagram.com")


#     elif c.lower().startswith("play"):
#         # Strip "play " prefix and remove spaces to match library keys
#         song = c.lower().replace("play", "", 1).strip().replace(" ", "")
#         if song in musiclibrary.music:
#             link = musiclibrary.music[song]
#             speak(f"Playing {song}")
#             webbrowser.open(link)
#         else:
#             speak(f"Sorry, I couldn't find {song} in the music library")


#     elif "the time" in c.lower():
#         # Formats time to e.g. "04:22 PM"
#         current_time = datetime.datetime.now().strftime("%I:%M %p")
#         speak(f"The current time is {current_time}")


#     elif "wikipedia" in c.lower():
#         speak("Searching on Wikipedia")
#         # Strip all common filler words to isolate the actual search topic
#         query = c.lower()
#         for filler in ["search", "wikipedia", "on", "about", "for", "tell me", "who is", "what is"]:
#             query = query.replace(filler, "")
#         query = query.strip()

#         if not query:
#             speak("Please tell me what you want to search on Wikipedia.")
#         else:
#             try:
#                 results = wikipedia.summary(query, sentences=2)
#                 speak("According to Wikipedia")
#                 speak(results)
#             except wikipedia.exceptions.DisambiguationError as e:
#                 speak(f"There are multiple results for {query}. Please be more specific.")
#                 print(f"Disambiguation options: {e.options[:5]}")
#             except wikipedia.exceptions.PageError:
#                 speak(f"Sorry, I couldn't find a Wikipedia page for {query}.")
#             except Exception as e:
#                 speak("Sorry, I ran into an error while searching Wikipedia.")
#                 print(f"Wikipedia error: {e}")

    
#     elif "open vs code" in c.lower():
#         codepath= "/Users/swarooppawar/Downloads/Visual Studio Code.app"
#         os.system(f"open '{codepath}'")
#         speak("Opening V S Code")
        
if __name__ == "__main__":
    wishme() #Calls the greeting code

    try:
        with sr.Microphone() as source:
            print("Calibrating microphone for ambient noise...")
            recognizer.adjust_for_ambient_noise(source, duration=1)
    except OSError as e:
        print("Microphone/Audio device error:", e)
        raise SystemExit(1)

    while True:
        try:
            with sr.Microphone() as source:
                print("Listening for wake word 'Tuesday'...")
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
                word = recognizer.recognize_google(audio) #Stimulates Google Speech Recognition

            print("Heard:", word)

            if "tuesday" in word.lower():   # More flexible check
                speak("Yes")

                with sr.Microphone() as source:
                    print("Tuesday Active... Say your command")
                    audio = recognizer.listen(source, timeout=8, phrase_time_limit=10)

                command = recognizer.recognize_google(audio) #Stimulates Google Speech Recognition
                if command.lower().strip() in {"exit", "quit", "stop listening", "goodbye"}:
                    speak("Goodbye!")
                    break
                processCommand(command)

        except sr.WaitTimeoutError:
            continue
        except sr.UnknownValueError:
            print("Sorry, I could not understand the audio.") #If the audio is not understood
        except sr.RequestError as e:
            print(f"Could not request results from Google Speech Recognition service; {e}")
        except OSError as e:
            print("Microphone/Audio device error:", e)
            break
        except KeyboardInterrupt:
            print("\nShutting down Tuesday.")
            break
        except Exception as e:
            print("Error:", e)
