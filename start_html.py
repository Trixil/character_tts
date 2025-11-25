from flask import Flask, render_template, jsonify, request, redirect, url_for
from flask_socketio import SocketIO, emit
import os
import json
import logging
import string
from llm_io import chatbot_interaction
from tts_io import generate_tts_audio
from transcribe import listen_and_transcribe
from playsound import playsound
import whisper
import speech_recognition as sr
import re
from pydub import AudioSegment
from pydub.playback import play

app = Flask(__name__)
socketio = SocketIO(app)

# Suppress Flask's logging for requests
log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

conversation_log = []
voice_idx = 1
character_data = {"": ""}
model = whisper.load_model("small")

recognizer = sr.Recognizer()
with sr.Microphone() as source:
    print("Adjusting for ambient noise...")
    recognizer.adjust_for_ambient_noise(source, duration=1)

CHARACTER_CARDS_DIR = 'character_cards'  # Directory to save character cards

# Ensure the directory exists
if not os.path.exists(CHARACTER_CARDS_DIR):
    os.makedirs(CHARACTER_CARDS_DIR)

def load_character_imgs():
    character_imgs = {}
    
    # Iterate over each file in CHARACTER_CARDS_DIR
    for filename in os.listdir(CHARACTER_CARDS_DIR):
        if filename.endswith('.json'):
            character_name = filename.replace('.json', '')
            json_file_path = os.path.join(CHARACTER_CARDS_DIR, filename)
            
            # Load the JSON data
            with open(json_file_path, 'r') as f:
                character_data = json.load(f)
            
            image_path = character_data.get('Image')  # Ensure 'Image' field exists
            
            if image_path:
                character_imgs[character_name] = image_path
            else:
                character_imgs[character_name] = None  # Handle cases where 'Image' might be missing
    
    return character_imgs

@app.route('/')
def index():
    # List all saved character cards
    character_cards = [f.replace('.json', '') for f in os.listdir(CHARACTER_CARDS_DIR) if f.endswith('.json')]
    character_imgs = load_character_imgs()
    return render_template('index.html', character_cards=character_cards, character_imgs=character_imgs)

@app.route('/start_conversation', methods=['GET', 'POST'])
def start_conversation():
    global conversation_log
    global character_data
    
    if request.method == 'POST':
        character_cards = [f.replace('.json', '') for f in os.listdir(CHARACTER_CARDS_DIR) if f.endswith('.json')]
        character_imgs = load_character_imgs()

        selected_card = request.form.get('selected_card')
        if selected_card:
            # Load the selected character card data
            file_path = os.path.join(CHARACTER_CARDS_DIR, f"{selected_card}.json")
            with open(file_path, 'r') as file:
                character_data = json.load(file)
            
            # Pass the character data to the conversation loop
            return render_template('conversation.html', character_data=character_data, character_cards=character_cards, character_imgs=character_imgs)
    
    return redirect(url_for('index'))

@app.route('/get_conversation')
def get_conversation():
    global conversation_log
    return jsonify(conversation_log)

@app.route('/character_card', methods=['GET', 'POST'])
def character_card():
    if request.method == 'POST':
        example_dialogue = request.form.get('example_dialogue')

        parsed_dialogue = example_dialogue.replace("#{character}", request.form.get('name'))
        
        character_data = {
            "Name": request.form.get('name'),
            "Personality": request.form.get('personality'),
            "Appearance": request.form.get('appearance'),
            "Likes": request.form.get('likes'),
            "Dislikes": request.form.get('dislikes'),
            "Example Dialogue": parsed_dialogue,
            "Scenario": request.form.get('scenario'),
            "Instructions": request.form.get('model_instructions')
        }
        # Save the character card to a file
        file_path = os.path.join(CHARACTER_CARDS_DIR, f"{character_data['Name']}.json")
        with open(file_path, 'w') as file:
            json.dump(character_data, file, indent=4)

        return redirect(url_for('index'))
    return render_template('character_card.html')

@socketio.on('conversation_io')
def conversation_io(data=None):
    global voice_idx
    global character_data
    global conversation_log
    global model
    # Start conversation loop

    user_message = data.get('user_message') if data else None

    if not user_message:


        # Use the microphone as source for input
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            print("Adjusting for ambient noise...")
            emit('mic_ambient')
            recognizer.adjust_for_ambient_noise(source, duration=1)  # Adjusts for background noise
            print("Listening...")
            emit('mic_started')
            audio_data = recognizer.listen(source, phrase_time_limit=5)  # Listen to the source
            print("Processing audio...")
            emit('mic_processing')
            # Save the audio to a temporary file
            with open("static/temp.wav", "wb") as f:
                f.write(audio_data.get_wav_data())
                f.flush()  # Ensure data is written to disk

        temp_file_path = os.path.join(os.getcwd(), "static", "temp.wav")

        # Transcribe the audio using Whisper
        result = model.transcribe(temp_file_path)
        text = result['text']
        print(f"Transcribed Text: {text}")

        user_input = text
        emit('mic_stopped')
    else:
        user_input = user_message

    emit('update_conversation', {"role": "user", "content": user_input}, broadcast=True)

    #user_input = input('Enter a response:')
    if user_input.lower() in ["exit", "exit."]:
        return "Ending conversation."
    
    #conversation_log.append({"role": "user", "content": user_input})
    # Call the chatbot interaction function with character data
    response, conversation_log = chatbot_interaction(user_input, conversation_log, character_data)
    emit('update_conversation', {"role": "assistant", "content": response}, broadcast=True)
    generate_tts_audio(response, 'voice_output/voice_' + str(voice_idx) + '.mp3')

    #response = 'Response number UUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUU\nUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUU\nUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUU' + str(voice_idx)
    #print(response)
    #response = 'Response number ' + str(voice_idx)
    #conversation_log.append({"role": "assistant", "content": response})
    # Play the generated audio file

    base_path = 'voice_output/voice_' + str(voice_idx) + '.mp3'
    
    # Variations of file paths to try
    path_variations = [
        base_path,
        r'voice_output/voice_' + str(voice_idx) + '.mp3',  # raw string
        'voice_output\\voice_' + str(voice_idx) + '.mp3',  # with backslashes
        'voice_output//voice_' + str(voice_idx) + '.mp3',  # with double slashes
        os.path.join('voice_output', 'voice_' + str(voice_idx) + '.mp3'),  # using os.path.join
        './voice_output/voice_' + str(voice_idx) + '.mp3',  # with relative path
        '.\\voice_output\\voice_' + str(voice_idx) + '.mp3',  # with relative path and backslashes
        os.path.abspath(base_path),  # absolute path
    ]

    # Try to play the sound using each variation of the path
    for path in path_variations:
        try:
            print(f"Trying path: {path}")
            playsound(path)
            print(f"Success: Played sound with path {path}")
            voice_idx += 1
            return  # If successful, exit the function
        except Exception as e:
            print(f"Failed to play sound with path {path}: {str(e)}")

    #playsound('voice_output/voice_' + str(voice_idx) + '.mp3')
    # Play the .mp3 file

    return jsonify({'response': response})  # Return as JSON
    
@app.route('/conversation', methods=['POST'])
def conversation():
    global conversation_log
    global character_data
    conversation_log = []

    # Log the entire request object
    print("Request data received:", request.data)
    print("Form data received:", request.form)

    data = request.json  # Access JSON data
    selected_card = data.get('selected_card')

    if not selected_card:
        return {"error": "No selected_card provided"}, 400

    # Load the selected character card
    card_file_path = os.path.join(CHARACTER_CARDS_DIR, f"{selected_card}.json")
    with open(card_file_path, 'r') as file:
        character_data = json.load(file)
    
    if not character_data:
        return "No character data provided."
    
    return character_data
    #voice_samples_dir = r'C:\\Users\\Hello\\wAIfu_tts\\voice_output'

    # Check if the directory exists, create it if it doesn't
    #if not os.path.exists(voice_samples_dir):
    #    os.makedirs(voice_samples_dir)
    

if __name__ == "__main__":
    socketio.run(app, debug=True)
