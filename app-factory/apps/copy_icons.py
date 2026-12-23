import os
import shutil

# Get the directory where this Python script is located
base_dir = os.path.dirname(os.path.abspath(__file__))

# Source images folder
images_dir = os.path.join(base_dir, "0- Icons for build")

# Supported image extensions
image_extensions = (
    ".png", ".jpg", ".jpeg", ".ico", ".gif",
    ".bmp", ".webp", ".svg", ".tiff", ".tif"
)

if os.path.isdir(images_dir):

    for filename in os.listdir(images_dir):

        # Check if the file has an image extension
        if filename.lower().endswith(image_extensions):

            # Get image name without extension
            folder_name = os.path.splitext(filename)[0]

            # Check for a matching destination folder
            destination_dir = os.path.join(base_dir, folder_name)

            if os.path.isdir(destination_dir):

                source_file = os.path.join(images_dir, filename)
                destination_file = os.path.join(destination_dir, filename)

                # Copy the image
                shutil.copy2(source_file, destination_file)

                print(f"Copied: {filename} -> {folder_name}/")

else:
    print("The 'images' folder does not exist.")

print("Finished!")
