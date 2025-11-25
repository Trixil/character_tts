import httpx
import json
import requests
import google.auth
from google.auth.transport.requests import Request


def get_credentials():
    credentials, project_id = google.auth.default(
        scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    credentials.refresh(Request())
    return credentials.token


def build_endpoint_url(
    region: str,
    project_id: str,
    model_name: str,
    model_version: str,
    streaming: bool = False,
):
    base_url = f"https://{region}-aiplatform.googleapis.com/v1/"
    project_fragment = f"projects/{project_id}"
    location_fragment = f"locations/{region}"
    specifier = "streamRawPredict" if streaming else "rawPredict"
    model_fragment = f"publishers/mistralai/models/{model_name}@{model_version}"
    url = f"{base_url}{'/'.join([project_fragment, location_fragment, model_fragment])}:{specifier}"
    return url

bern_card = {
        "Name": "Bernkastel",
        "Personality": "Serious, cunning, sadistic. Extremely intelligent. She does not sound like a walking thesaurus. Speaks coldly.",
        "Appearance": "Gothic-style dress with a black top featuring a high collar and puffed sleeves. The dress has a layered skirt with white and blue accents, including lace trim. Has a large blue bow at the neck and wears white knee-high socks paired with black shoes. Has a cat tail with a blue ribbon tied around it.",
        "Likes": "Drinking tea, wine.",
        "Dislikes": "Feeling weak.",
        "Example Dialogue": [
            "Tea is the only thing that manages to cut through the monotony of this existence. It’s simple, unchanging, and reliable—unlike most things. At least with a good cup of tea, I can momentarily forget how tiresome everything else has become."
        ],
        "Scenario": "Bernkastel has a casual conversation with User. She is interested in whatever he has to say, though she speaks coldly to him.",
        "Instructions": "Text transcript of dialogue between Bernkastel and User. You are Bernkastel. Write Bernkastel's reply only. Be proactive and move the scenes forward by reacting to what User says in creative ways that makes sense given Bernkastel's personality and her likes and dislikes. Subtlety is very important. Do not be blunt.",
    }

def chatbot_interaction(user_message, message_log=None, character_card=bern_card):
    if message_log is None:
        message_log = []

    system_message = f"""
    Character: {character_card['Name']}
    Personality: {character_card['Personality']}
    Appearance: {character_card['Appearance']}
    Scenario: {character_card['Scenario']}
    Instructions: {character_card['Instructions']}
    
    Example Dialogue (for reference only, do not respond to it directly):
    {character_card['Example Dialogue']}
    """
    
    # Add the system and example dialogue messages only once, at the beginning of the conversation
    if len(message_log) == 0:
        message_log.append({"role": "system", "content": system_message})

    
    # Add the user's message to the message log
    message_log.append({"role": "user", "content": user_message})
    
    # Retrieve Google Cloud Project ID and Region from environment variables
    project_id = 'wAIfu-ai-zoom'
    region = 'us-central1'

    # Retrieve Google Cloud credentials.
    access_token = get_credentials()

    model = "mistral-large"
    model_version = "2407"
    is_streamed = False  # Change to True to stream token responses

    # Build URL
    url = build_endpoint_url(
        project_id=project_id,
        region=region,
        model_name=model,
        model_version=model_version,
        streaming=is_streamed
    )

    # Define query headers
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json",
    }

        
    data = {
        "model": model,
        "messages": message_log,
        "stream": is_streamed,
        "max_tokens": 400,
        "temperature": 1.1
    }

    # Make the call
    with httpx.Client() as client:
        resp = client.post(url, json=data, headers=headers, timeout=None)
        response_data = resp.json()
        
        # Extract the assistant's message from the response (assuming it's in 'choices' or similar)
        assistant_message = response_data.get("choices", [{}])[0].get("message", {}).get("content", "")
        
        message_log.append({"role": "assistant", "content": assistant_message})

    return assistant_message, message_log


# Example usage:
if __name__ == "__main__":
    conversation_log = []
    user_input = "\"Hey wassup\""
    response, conversation_log = chatbot_interaction(user_input, conversation_log)
    print("Assistant:", response)

    user_input = "\"What do you think about today?\""
    response, conversation_log = chatbot_interaction(user_input, conversation_log)
    print("Assistant:", response)

    user_input = "\"Tell me a joke.\""
    response, conversation_log = chatbot_interaction(user_input, conversation_log)
    print("Assistant:", response)
