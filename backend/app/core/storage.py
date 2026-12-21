import os
import shutil
from typing import BinaryIO
import uuid

# In a production environment, you would use boto3 for S3/MinIO.
# This abstraction preserves local dev workflow while preparing for S3.

_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_DEFAULT_UPLOADS = os.path.join(_BACKEND_DIR, "uploads")

class StorageService:
    def __init__(self, base_dir: str = _DEFAULT_UPLOADS):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def save_file(self, file_name: str, file_obj: BinaryIO) -> str:
        """
        Saves a file safely within base_dir and returns the storage path/URI.
        """
        safe_name = os.path.basename(file_name) or "unnamed_file"
        unique_filename = f"{uuid.uuid4()}_{safe_name}"
        file_path = os.path.join(self.base_dir, unique_filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file_obj, buffer)
            
        return file_path

    def delete_file(self, file_path: str) -> bool:
        """
        Deletes a file from storage with path traversal protection.
        """
        abs_base = os.path.abspath(self.base_dir)
        abs_target = os.path.abspath(file_path)
        if not abs_target.startswith(abs_base):
            return False
        if os.path.exists(abs_target):
            os.remove(abs_target)
            return True
        return False

storage_service = StorageService()
