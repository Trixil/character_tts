import whisper
import speech_recognition as sr

def listen_and_transcribe():
    # Load the whisper model (can be 'tiny', 'base', 'small', 'medium', 'large')
    model = whisper.load_model("base")

    # Use the microphone as source for input
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("Adjusting for ambient noise...")
        recognizer.adjust_for_ambient_noise(source)  # Adjusts for background noise
        print("Listening...")
        audio_data = recognizer.listen(source)  # Listen to the source
        print("Processing audio...")

        # Save the audio to a temporary file
        with open("temp.wav", "wb") as f:
            f.write(audio_data.get_wav_data())

    # Transcribe the audio using Whisper
    result = model.transcribe("temp.wav")
    text = result['text']
    print(f"Transcribed Text: {text}")

    return text

if __name__ == "__main__":
    text = listen_and_transcribe()
