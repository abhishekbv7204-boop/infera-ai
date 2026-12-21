import requests
import uuid

BASE_URL = "http://localhost:8000/api/v1"

def setup_demo():
    print("Setting up demo data...")
    email = f"demo_{uuid.uuid4().hex[:6]}@example.com"
    password = "password123"

    # Register
    res = requests.post(f"{BASE_URL}/auth/register", json={
        "email": email,
        "password": password,
        "name": "Demo User"
    })
    
    if res.status_code != 200:
        print("Registration failed:", res.text)
        return
        
    print(f"Registered demo user: {email} / {password}")

    # Login
    res = requests.post(f"{BASE_URL}/auth/login", json={
        "email": email,
        "password": password
    })
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Upload Doc 1
    doc1_content = b"Service Agreement\n\nProvider agrees to deliver 10 software modules for $50,000 within 6 months. Late penalty is 5%. Termination notice is 30 days."
    res = requests.post(
        f"{BASE_URL}/documents/", 
        headers=headers,
        files={"file": ("Contract_A.txt", doc1_content, "text/plain")}
    )
    print("Uploaded Contract A:", res.json())

    # Upload Doc 2
    doc2_content = b"Service Agreement V2\n\nProvider agrees to deliver 12 software modules for $65,000 within 8 months. Late penalty is 10%. Termination notice is 60 days. Added an exclusivity clause."
    res = requests.post(
        f"{BASE_URL}/documents/", 
        headers=headers,
        files={"file": ("Contract_B.txt", doc2_content, "text/plain")}
    )
    print("Uploaded Contract B:", res.json())

    print("Demo setup complete.")
    with open("demo_credentials.txt", "w") as f:
        f.write(f"{email}\n{password}\n")

if __name__ == "__main__":
    setup_demo()
