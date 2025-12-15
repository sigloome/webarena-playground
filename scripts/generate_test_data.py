"""Replace the website placeholders with website domains from env_config
Generate the test data"""

import json
import os

from browser_env.env_config import *


def main() -> None:
    with open("config_files/test.raw.json", "r") as f:
        raw = f.read()
    raw = raw.replace("__GITLAB__", GITLAB)
    raw = raw.replace("__REDDIT__", REDDIT)
    raw = raw.replace("__SHOPPING__", SHOPPING)
    raw = raw.replace("__SHOPPING_ADMIN__", SHOPPING_ADMIN)
    raw = raw.replace("__WIKIPEDIA__", WIKIPEDIA)
    raw = raw.replace("__MAP__", MAP)
    with open("config_files/test.json", "w") as f:
        f.write(raw)
    # split to multiple files
    data = json.loads(raw)
    filtered_data = [
        item for item in data if item.get("sites") == ["shopping_admin"]
    ]
    config_dir = "config_files"
    for name in os.listdir(config_dir):
        if name.endswith(".json") and name[:-5].isdigit():
            os.remove(os.path.join(config_dir, name))
    for idx, item in enumerate(filtered_data):
        task_id = item["task_id"]
        with open(f"{config_dir}/{task_id}.json", "w") as f:
            json.dump(item, f, indent=2)


if __name__ == "__main__":
    main()
