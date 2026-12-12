import time
import requests

API_URL = "http://todo-api-service/todos"

def check_todos():
    try:
        response = requests.get(API_URL)
        todos = response.json()
        for todo in todos:
            if todo.get('priority') == 'High':
                print(f"🚨 NOTIFICATION: High priority task added: {todo.get('text')}", flush=True)
    except Exception as e:
        print(f"Error checking todos: {e}", flush=True)

if __name__ == '__main__':
    print("Notification service started...", flush=True)
    while True:
        check_todos()
        time.sleep(15) # Check every 15 seconds