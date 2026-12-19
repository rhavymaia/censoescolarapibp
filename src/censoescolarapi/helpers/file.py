import json


def read(fileName):
    try:
        with open(fileName, "r") as file:
            data = json.load(file)
        return data
    except FileNotFoundError:
        print(f"Error: '{fileName}' file was not found.")
