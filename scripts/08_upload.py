"""Upload the project to Hugging Face. New pages start PRIVATE.

Log in first:            .venv/bin/hf auth login
See what would be sent:  .venv/bin/python scripts/08_upload.py --check
Upload one part:         .venv/bin/python scripts/08_upload.py page    (or: model, demo)
Change a public page:    .venv/bin/python scripts/08_upload.py page --public

page  = the web page of saved answers
model = the merged model (7.3 GB, so it takes a long time)
demo  = the live demo. It needs the model, and an account that is at least 30 days old.
"""

import sys
from pathlib import Path

from huggingface_hub import HfApi, Volume
from huggingface_hub.utils import filter_repo_objects

FOLDERS = {"page": "page", "model": "models/tellertune-merged", "demo": "demo"}
NAMES = {"page": "tellertune-examples", "model": "tellertune-granite-4.2-3b", "demo": "tellertune"}
SKIP = ["__pycache__/*", "*.pyc", ".DS_Store", "template.html"]


def show_files(folder):
    files = [str(p.relative_to(folder)) for p in Path(folder).rglob("*") if p.is_file()]
    for name in sorted(filter_repo_objects(files, ignore_patterns=SKIP)):
        print(f"  {folder}/{name}  {(Path(folder) / name).stat().st_size / 1e6:.2f} MB")


def upload(part):
    api = HfApi()
    user = api.whoami()["name"]
    repo_id = f"{user}/{NAMES[part]}"
    repo_type = "model" if part == "model" else "space"
    options = {}
    if part == "page":
        options = {"space_sdk": "static"}
    if part == "demo":
        # The model appears inside the demo as a read-only folder called /model.
        model = Volume(type="model", source=f"{user}/{NAMES['model']}", mount_path="/model", read_only=True)
        options = {
            "space_sdk": "gradio", "space_hardware": "zero-a10g", "space_volumes": [model],
            "space_variables": [{"key": "MODEL_ID", "value": "/model"}],
        }
    api.create_repo(repo_id, repo_type=repo_type, private=True, exist_ok=True, **options)
    # Everyone sees a change to a public page at once, so it needs the extra word --public.
    private = api.repo_info(repo_id, repo_type=repo_type).private
    assert private or "--public" in sys.argv, f"{repo_id} is public. Add --public to change it."
    api.upload_folder(repo_id=repo_id, repo_type=repo_type, folder_path=FOLDERS[part], ignore_patterns=SKIP)
    print(f"Uploaded {part} ({'private' if private else 'public'}): {repo_id}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        for folder in FOLDERS.values():
            show_files(folder)
    elif len(sys.argv) > 1 and sys.argv[1] in FOLDERS:
        upload(sys.argv[1])
    else:
        print(__doc__)
