import json
import os

FILE_NAME = "finance_data.json"

def load_balance():
    # If the save file doesn't exist yet, start with 0 Ks
    if not os.path.exists(FILE_NAME):
        return 0
        
    try:
        with open(FILE_NAME, "r") as file:
            data = json.load(file)
            return data.get("balance", 0)
    except (json.JSONDecodeError, IOError):
        # If the file got accidentally emptied or corrupted, start safely at 0
        print("Data got accidentally emptied or corrupted")
        return 0

def save_balance(balance):
    data = {"balance": balance}
    
    with open(FILE_NAME, "w") as file:
        json.dump(data, file, indent=4)
