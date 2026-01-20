"""
Script to clear the processed_prs collection in MongoDB.
Run this to start fresh with the new PR tracking schema.

Usage:
    python clear_prs.py
"""
from pymongo import MongoClient

# Collection name constants - must match app/database.py
COLL_ARCHITECTURES = "aar_architectures"
COLL_PROCESSED_PRS = "aar_processed_prs"

def main():
    client = MongoClient('mongodb://localhost:27017')
    db = client['archsync_db']

    # Show current state
    print(f"Before: {db[COLL_PROCESSED_PRS].count_documents({})} processed PRs")

    # Clear processed_prs to start fresh
    result = db[COLL_PROCESSED_PRS].delete_many({})
    print(f"Deleted {result.deleted_count} processed_prs records")

    # Show final state
    print(f"After: {db[COLL_PROCESSED_PRS].count_documents({})} processed PRs")
    print(f"Architectures: {db[COLL_ARCHITECTURES].count_documents({})}")

if __name__ == "__main__":
    main()
