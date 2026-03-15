import requests
import json
import sys

base_url = "http://localhost:11434"
model_name = "llama3.2"

print(f"Pulling model {model_name} from Ollama local server...")
try:
    response = requests.post(f"{base_url}/api/pull", json={"name": model_name}, stream=True)
    if response.status_code == 200:
        for line in response.iter_lines():
            if line:
                data = json.loads(line)
                if "status" in data:
                    print(data["status"])
        print("Model downloaded successfully!")
    else:
        print(f"Failed to pull model: {response.status_code} {response.text}")
        sys.exit(1)
except requests.exceptions.RequestException as e:
    print(f"Error connecting to Ollama: {e}")
    sys.exit(1)
