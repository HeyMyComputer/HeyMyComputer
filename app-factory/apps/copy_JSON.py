import os
import shutil

# Source file
source_file = "app.json"

# Folders to exclude
excluded_folders = {"_template", "0- Icons for build"}

# Current directory
current_directory = os.getcwd()

for folder in os.listdir(current_directory):
    folder_path = os.path.join(current_directory, folder)

    # Check if it's a folder and not excluded
    if os.path.isdir(folder_path) and folder not in excluded_folders:
        destination = os.path.join(folder_path, source_file)

        shutil.copy2(source_file, destination)
        print(f"Copied app.json to: {folder}")

print("Done!")