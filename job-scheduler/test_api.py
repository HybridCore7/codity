import requests
import sys

API_BASE = "http://127.0.0.1:8000"

print("Logging in...")
login_res = requests.post(f"{API_BASE}/api/auth/login", data={"username": "test@example.com", "password": "password"})
if not login_res.ok:
    print(f"Login failed: {login_res.text}")
    sys.exit(1)
token = login_res.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

print("Fetching projects...")
res = requests.get(f"{API_BASE}/api/projects/", headers=headers)
if not res.ok:
    print(f"Projects failed: {res.text}")
    sys.exit(1)

project_id = res.json()[0]["id"]
print(f"Project ID: {project_id}")

print("Fetching queues...")
res = requests.get(f"{API_BASE}/api/projects/{project_id}/queues/", headers=headers)
if not res.ok:
    print(f"Queues failed: {res.text}")
    sys.exit(1)

queue_id = res.json()[0]["id"]
print(f"Queue ID: {queue_id}")

print("Sending OPTIONS request to jobs...")
res = requests.options(f"{API_BASE}/api/queues/{queue_id}/jobs/", headers=headers)
print(f"OPTIONS status: {res.status_code}")
print(f"OPTIONS headers: {res.headers}")

print("Sending POST request to jobs...")
res = requests.post(
    f"{API_BASE}/api/queues/{queue_id}/jobs/", 
    json={"payload": {"task": "process_video", "file_id": 12345}},
    headers=headers
)
print(f"POST status: {res.status_code}")
print(f"POST body: {res.text}")
