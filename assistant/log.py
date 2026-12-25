"""Write one JSON line per event, which CloudWatch can search and chart."""
import json


def log(event: str, **numbers) -> None:
    """Print the event at once. Never pass in what a student wrote."""
    print(json.dumps({"event": event, **numbers}), flush=True)