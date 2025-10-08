# utils/db_manager.py

from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError
from typing import List, Dict

# --- Configuration ---
# 'mongo' must match the service name defined in the docker-compose.yml file
MONGO_URI = "mongodb://mongo:27017/" 
DATABASE_NAME = "campus_wellness"
COLLECTION_NAME = "surveys"

# --- Database Connection Management ---

def get_db_collection():
    """
    Establishes connection to MongoDB, checks server status, 
    and returns the survey collection object.
    """
    try:
        # Set a short timeout for connection attempts (5 seconds)
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        
        # Check server status. Will raise ServerSelectionTimeoutError if connection fails.
        client.admin.command('ismaster') 
        
        db = client[DATABASE_NAME]
        return db[COLLECTION_NAME]
        
    except ServerSelectionTimeoutError:
        print("Error: Could not connect to MongoDB. Check if the 'mongo' service is running and accessible.")
        return None
    except Exception as e:
        print(f"An unexpected PyMongo error occurred during connection: {e}")
        return None

# --- CRUD Operations ---

def save_survey_data(data: dict) -> bool:
    """Saves a single anonymous survey entry to the database."""
    collection = get_db_collection()
    if collection is not None:
        try:
            result = collection.insert_one(data)
            return result.acknowledged
        except Exception as e:
            print(f"Error saving data: {e}")
            return False
    return False

def fetch_all_data() -> List[Dict]:
    """Fetches all survey data for analysis and visualization."""
    collection = get_db_collection()
    if collection is not None:
        try:
            # Fetch all documents, excluding MongoDB's default '_id' field
            return list(collection.find({}, {'_id': 0})) 
        except Exception as e:
            print(f"Error fetching data: {e}")
            return []
    return []