import csv
import os
from shared.ns_config import CSV_PATH

def get_participant_status(participant_id):
    """Checks the CSV to see if the subject is NEW, CAN_POST, or COMPLETE."""
    if not os.path.exists(CSV_PATH):
        return "NEW"
    
    sessions = []
    with open(CSV_PATH, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row['ID'] == participant_id:
                sessions.append(row['Session'])
    
    if "PRE" in sessions and "POST" in sessions:
        return "COMPLETE"
    elif "PRE" in sessions:
        return "CAN_POST"
    else:
        return "NEW"

def save_to_csv(data):
    """Saves one line of results. Folder and path are managed in ns_config."""
    file_exists = os.path.exists(CSV_PATH)
    with open(CSV_PATH, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=data.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(data)