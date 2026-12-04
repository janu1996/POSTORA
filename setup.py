
import os

folders = [
    "POSTORA",
    "POSTORA/static/css",
    "POSTORA/static/js",
    "POSTORA/static/images",
    "POSTORA/static/uploads",
    "POSTORA/templates"
]

files = [
    "POSTORA/app.py",
    "POSTORA/models.py",
    "POSTORA/config.py",
    "POSTORA/extensions.py",
    "POSTORA/requirements.txt",
    "POSTORA/.env",
    "POSTORA/.gitignore",
    "POSTORA/README.md",
    "POSTORA/templates/base.html",
    "POSTORA/templates/index.html",
    "POSTORA/templates/login.html",
    "POSTORA/templates/register.html",
    "POSTORA/templates/dashboard.html",
    "POSTORA/templates/brands.html",
    "POSTORA/templates/add_brand.html",
    "POSTORA/templates/content.html",
    "POSTORA/templates/create_post.html",
    "POSTORA/templates/edit_post.html",
    "POSTORA/templates/calendar.html",
    "POSTORA/templates/approvals.html",
    "POSTORA/templates/history.html",
    "POSTORA/templates/profile.html",
    "POSTORA/static/css/style.css",
    "POSTORA/static/js/script.js"
]

for folder in folders:
    os.makedirs(folder, exist_ok=True)

for file in files:
    if not os.path.exists(file):
        with open(file, "w", encoding="utf-8") as f:
            pass

print("POSTORA project structure created successfully!")
