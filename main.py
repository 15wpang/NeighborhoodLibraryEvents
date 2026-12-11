from config import COLLECTION_DAYS
from collectors import deerfield, vernon
from database.db import initialize_database, save_events


def main():

    print("Starting Neighborhood Library Events...")

    # Step 1: Initialize database
    initialize_database()

    print("Database initialized.")

    # Step 2: Collect and save events from each library
    for collector in (deerfield, vernon):

        print(f"Collecting {collector.LIBRARY_NAME} events...")

        events = collector.collect_events(days=COLLECTION_DAYS)

        save_events(events)

        print(f"Saved {len(events)} events.")

    print("Application finished.")


if __name__ == "__main__":
    main()
