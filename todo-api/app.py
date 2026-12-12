from flask import Flask, request, jsonify
import requests
import uuid
import datetime
import json
import os

app = Flask(__name__)

# Path to the persistent storage
DATA_FILE = "/data/todos.json"

def load_todos():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_todos():
    with open(DATA_FILE, 'w') as f:
        json.dump(todos, f)

todos = load_todos()

@app.route('/todos', methods=['POST'])
def create_todo():
    data = request.json
    text = data.get('text', '')
    
    if not text:
        return jsonify({"error": "Text is required"}), 400

    try:
        nlp_response = requests.post('http://nlp-service/process', json={"text": text})
        nlp_data = nlp_response.json()
    except Exception as e:
        return jsonify({"error": "NLP Service unavailable", "details": str(e)}), 503

    todo_id = str(uuid.uuid4())[:8]
    todo = {
        "id": todo_id,
        "text": text,
        "category": nlp_data.get("category"),
        "priority": nlp_data.get("priority"),
        "tags": nlp_data.get("tags"),
        "created_at": datetime.datetime.now().isoformat()
    }
    
    todos[todo_id] = todo
    save_todos() # Save to disk!
    
    return jsonify(todo), 201

@app.route('/todos', methods=['GET'])
def get_todos():
    return jsonify(list(todos.values()))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)