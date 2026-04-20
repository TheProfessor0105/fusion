#!/usr/bin/env python
import requests
import json

# Read the CSV file and upload
with open('test_import.csv', 'rb') as f:
    files = {'file': f}
    response = requests.post('http://127.0.0.1:8000/api/users/import/', files=files)

result = response.json()
print(json.dumps(result, indent=2))
