import os
from pathlib import Path

RESULT_BASE_DIR = Path("IndiaKanoon2/")

def check_empty_folders():
    """Check for empty folders and report which keys might have data issues."""
    empty_folders = []
    
    if not RESULT_BASE_DIR.exists():
        print("[!] IndiaKanoon2 directory not found")
        return
    
    for folder in RESULT_BASE_DIR.iterdir():
        if folder.is_dir():
            # Count total downloaded files in this folder tree
            total_files = 0
            for txt_file in folder.rglob("*.txt"):
                total_files += 1
            
            if total_files == 0:
                # Check if folder has any subdirectories
                has_subdirs = any(folder.iterdir())
                status = "EMPTY (but has subdirs)" if has_subdirs else "COMPLETELY EMPTY"
                empty_folders.append((folder.name, status))
    
    if empty_folders:
        print(f"\n[!] Found {len(empty_folders)} folders with 0 documents:\n")
        for folder_name, status in empty_folders:
            print(f"  - {folder_name}: {status}")
        print("\n[*] These might have wrong PAGE_ID values or URL issues.")
    else:
        print("[✓] All folders have documents. No issues found.")

if __name__ == "__main__":
    check_empty_folders()
