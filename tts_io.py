import requests
import sys

CHUNK_SIZE = 1024

voice_id = "FTOFGe8AdNSOlPZmniKm"
api_key = ""

# Correct API endpoint with the voice ID
url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"

headers = {
    "Accept": "audio/mpeg",
    "Content-Type": "application/json",
    "xi-api-key": api_key
}

def generate_tts_audio(text, voice_file):
    # Payload data with dynamic text
    data = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": 0.57,
            "similarity_boost": 0.58,
            "style": 0.20
        }
    }

    # Send POST request to the ElevenLabs API
    response = requests.post(url, json=data, headers=headers)

    # Save the audio response to an MP3 file
    with open(voice_file, 'wb') as f:
        for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
            if chunk:
                f.write(chunk)

    print('TTS audio saved as ' + voice_file)

if __name__ == "__main__":
    # Check if a text argument was provided
    if len(sys.argv) > 1:
        text_input = sys.argv[1]
        generate_tts_audio(text_input)
    else:
        print("Please provide the text as a command-line argument.")
