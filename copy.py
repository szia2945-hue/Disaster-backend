import os
import shutil

source = os.getcwd()
destination = os.path.join(source, "Meri_Important_Files")

if os.path.exists(destination):
    shutil.rmtree(destination)

os.makedirs(destination)
count = 0

for root, dirs, files in os.walk(source):
    # .venv-ai aur bakwas folders ko ignore karo
    if "venv" in root or "__pycache__" in root or ".git" in root:
        continue
    
    for file in files:
        # Sirf Python (.py) aur HTML (.html) files lo
        if file.endswith(".py") or file.endswith(".html"):
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(root, source)
            dest_folder = os.path.join(destination, rel_path)
            os.makedirs(dest_folder, exist_ok=True)
            
            shutil.copy2(full_path, dest_folder)
            print(f"✅ {file} copy ho gayi")
            count += 1

print(f"\n🎉 Ho gaya! Total {count} files copy hui hain.")
print(f"📂 Folder ka naam: {destination}")
