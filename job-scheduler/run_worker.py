import time
import json
import logging
import argparse
import requests
import random
from typing import Dict, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger("WorkerNode")

API_BASE = "http://127.0.0.1:8000"

def get_auth_token(email: str, password: str) -> str:
    logger.info(f"Authenticating as {email}...")
    res = requests.post(f"{API_BASE}/api/auth/login", data={"username": email, "password": password})
    if not res.ok:
        logger.error(f"Failed to authenticate: {res.text}")
        raise ValueError("Authentication failed. Please check your email and password.")
    return res.json()["access_token"]

def register_worker(token: str) -> str:
    logger.info("Registering worker node with the cluster...")
    headers = {"Authorization": f"Bearer {token}"}
    res = requests.post(
        f"{API_BASE}/api/workers", 
        json={"name": f"worker-node-{random.randint(1000, 9999)}"},
        headers=headers
    )
    if not res.ok:
        raise ValueError(f"Failed to register worker: {res.text}")
    
    worker_id = res.json()["id"]
    logger.info(f"Successfully registered worker ID: {worker_id}")
    return worker_id

def send_heartbeat(token: str, worker_id: str):
    requests.post(
        f"{API_BASE}/api/workers/{worker_id}/heartbeat",
        headers={"Authorization": f"Bearer {token}"}
    )

def fetch_queues(token: str) -> list:
    headers = {"Authorization": f"Bearer {token}"}
    # First get projects
    pres = requests.get(f"{API_BASE}/api/projects/", headers=headers)
    if not pres.ok or not pres.json():
        return []
    
    project_id = pres.json()[0]["id"]
    qres = requests.get(f"{API_BASE}/api/projects/{project_id}/queues/", headers=headers)
    return qres.json() if qres.ok else []

def process_job(job: Dict[str, Any]) -> bool:
    """
    Simulate processing a job. Returns True for success, False for failure.
    """
    payload = job.get("payload", {})
    task_name = payload.get("task", "unknown_task")
    
    logger.info(f"Started processing job {job['id']} (Task: {task_name})")
    
    # Simulate processing time between 2 to 5 seconds
    processing_time = random.uniform(2, 5)
    time.sleep(processing_time)
    
    # Simulate a 10% chance of random failure to demonstrate retries/DLQ in the UI
    if random.random() < 0.10:
        logger.warning(f"Job {job['id']} simulated a processing failure!")
        return False
        
    logger.info(f"Successfully processed job {job['id']} in {processing_time:.2f}s")
    return True

def main():
    parser = argparse.ArgumentParser(description="JobFlow Distributed Worker Node")
    parser.add_argument("--email", required=True, help="Email address to authenticate with")
    parser.add_argument("--password", required=True, help="Password to authenticate with")
    args = parser.parse_args()

    try:
        token = get_auth_token(args.email, args.password)
        worker_id = register_worker(token)
    except Exception as e:
        logger.error(str(e))
        return

    logger.info("Worker is online and waiting for jobs...")
    
    last_heartbeat = time.time()
    
    try:
        while True:
            # Send heartbeat every 30 seconds
            if time.time() - last_heartbeat > 30:
                send_heartbeat(token, worker_id)
                last_heartbeat = time.time()

            # Find a queue to poll
            queues = fetch_queues(token)
            if not queues:
                time.sleep(2)
                continue
            
            job_claimed = False
            headers = {"Authorization": f"Bearer {token}"}
            
            for queue in queues:
                # Attempt to claim a job from this queue
                claim_res = requests.post(f"{API_BASE}/api/queues/{queue['id']}/jobs/claim", headers=headers)
                
                if claim_res.ok and claim_res.json():
                    job = claim_res.json()
                    job_claimed = True
                    
                    # Process the job
                    success = process_job(job)
                    
                    # Report outcome
                    status = "completed" if success else "failed"
                    requests.put(
                        f"{API_BASE}/api/queues/{queue['id']}/jobs/{job['id']}/status",
                        json={"status": status},
                        headers=headers
                    )
                    break # Break inner loop, start polling from the beginning to respect priorities
            
            if not job_claimed:
                # No jobs found in any queue, sleep before polling again
                time.sleep(1)
                
    except KeyboardInterrupt:
        logger.info("Worker node shutting down gracefully.")
        # Mark worker as inactive
        requests.delete(f"{API_BASE}/api/workers/{worker_id}", headers={"Authorization": f"Bearer {token}"})

if __name__ == "__main__":
    main()
