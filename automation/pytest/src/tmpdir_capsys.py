import json


def save_dict(_dict, filepath):
    """Save UTF-8 JSON without touching the destination if serialization fails."""
    serialized = json.dumps(_dict, ensure_ascii=False)
    with open(filepath, "w", encoding="utf-8") as output:
        output.write(serialized)
    print("saved")
