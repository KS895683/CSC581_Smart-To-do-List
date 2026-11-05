from flask import Flask, request, jsonify
import re

app = Flask(__name__)

# Simple rule-based NLP for demonstration purposes
def analyze_text(text):
    text_lower = text.lower()
    
    # Determine Category
    if any(word in text_lower for word in ['work', 'project', 'meeting', 'email']):
        category = "Work"
    elif any(word in text_lower for word in ['buy', 'groceries', 'store', 'milk']):
        category = "Shopping"
    elif any(word in text_lower for word in ['gym', 'run', 'doctor', 'health']):
        category = "Health"
    else:
        category = "Personal"

    # Determine Priority
    if any(word in text_lower for word in ['urgent', 'asap', 'friday', 'deadline', 'now']):
        priority = "High"
    elif any(word in text_lower for word in ['tomorrow', 'next week']):
        priority = "Medium"
    else:
        priority = "Low"

    # Extract Tags (simple word extraction)
    words = re.findall(r'\b\w+\b', text_lower)
    tags = [w for w in words if len(w) > 3][:3] # Just grab 3 words as tags

    return {
        "category": category,
        "priority": priority,
        "tags": tags
    }

@app.route('/process', methods=['POST'])
def process():
    data = request.json
    text = data.get('text', '')
    if not text:
        return jsonify({"error": "No text provided"}), 400
    
    result = analyze_text(text)
    return jsonify(result)

if __name__ == '__main__':
    # MUST bind to 0.0.0.0 so the sidecar and other pods can reach it
    app.run(host='0.0.0.0', port=5000)
    