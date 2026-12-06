import json


def save_dict(_dict, filepath):
    with open(filepath, "w", encoding="utf-8") as output:
        json.dump(_dict, output, ensure_ascii=False)
    print("saved")
