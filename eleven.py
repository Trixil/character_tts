import requests

api_key = ''

def get_voices(api_key):
    url = "https://api.elevenlabs.io/v1/voices"
    headers = {
        "Accept": "application/json",
        "xi-api-key": api_key
    }

    response = requests.get(url, headers=headers)

    if response.status_code == 200:
        voices = response.json()
        for voice in voices['voices']:
            print(f"Voice Name: {voice['name']}")
            print(f"Voice ID: {voice['voice_id']}\n")
    else:
        print(f"Failed to retrieve voices. Status code: {response.status_code}")
        print(f"Response: {response.text}")

if __name__ == "__main__":
    get_voices(api_key)