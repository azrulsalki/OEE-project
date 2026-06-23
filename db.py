from pymongo import MongoClient
from bson import ObjectId
from dotenv import load_dotenv
import os

load_dotenv()

mongo_url = os.getenv('MONGODB_ATLAS_CLUSTER_URL')

class MongoDB:
    def __init__(self, db_name="OEEdb", connection_string=mongo_url):
        self.client = MongoClient(connection_string)
        self.db = self.client[db_name]
        self.collection = self.client[db_name]["production_records"]

    # CREATE
    def insert(self, collection: str, data: dict):
        result = self.db[collection].insert_one(data)
        return str(result.inserted_id)

    # READ ALL
    def find_all(self, collection: str):
        return list(self.db[collection].find())

    # READ ONE (by id)
    def find_by_id(self, collection: str, id: str):
        return self.db[collection].find_one({"_id": ObjectId(id)})

    
    def find(self, collection: str, query: dict):
        return list(
        self.db[collection].find(query)
        )

    def find_one(self, collection_name: str, query: dict):
        """
        Return a single document from MongoDB collection.
        """

        collection = self.db[collection_name]

        result = collection.find_one(query)

        if result:
            result["_id"] = str(result["_id"])  # convert ObjectId → string

        return result