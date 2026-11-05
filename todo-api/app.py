from flask import Flask, request, jsonify
import requests
import uuid
import datetime

app = Flask(__name__)

# In-memory storage for Milestone 2 (will become PVC-backed later)
todos = {}

@app.route('/todos', methods=['POST'])
def create_todo():
    data = request.json
    text = data.get('text', '')
    
    if not text:
        return jsonify({"error": "Text is required"}), 400

    # 1. Send to NLP Processor via Kubernetes DNS
    try:
        nlp_response = requests.post('http://nlp-service/process', json={"text": text})
        nlp_data = nlp_response.json()
    except Exception as e:
        return jsonify({"error": "NLP Service unavailable", "details": str(e)}), 503

    # 2. Construct Todo object
    todo_id = str(uuid.uuid4())[:8]
    todo = {
        "id": todo_id,
        "text": text,
        "category": nlp_data.get("category"),
        "priority": nlp_data.get("priority"),
        "tags": nlp_data.get("tags"),
        "created_at": datetime.datetime.now().isoformat()
    }
    
    # 3. Save (In-memory for now)
    todos[todo_id] = todo
    
    return jsonify(todo), 201

@app.route('/todos', methods=['GET'])
def get_todos():
    return jsonify(list(todos.values()))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
    