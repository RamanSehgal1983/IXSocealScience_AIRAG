#!/usr/bin/env python3
"""
Document Manager for Agentic RAG
Helps manage PDF documents and versioning for the RAG system.
"""

import os
import json
import hashlib
import shutil
from datetime import datetime
from pathlib import Path

class DocumentManager:
    def __init__(self, project_root=None):
        """Initialize document manager with project paths."""
        if project_root is None:
            self.project_root = Path(__file__).parent
        else:
            self.project_root = Path(project_root)
        
        self.data_raw = self.project_root / "data" / "raw"
        self.data_storage = self.project_root / "data" / "storage"
        self.metadata_file = self.project_root / "data" / "document_metadata.json"
        
        # Ensure directories exist
        self.data_raw.mkdir(parents=True, exist_ok=True)
        self.data_storage.mkdir(parents=True, exist_ok=True)
        
        # Load or create metadata
        self.metadata = self._load_metadata()
    
    def _load_metadata(self):
        """Load document metadata from file."""
        if self.metadata_file.exists():
            with open(self.metadata_file, 'r') as f:
                return json.load(f)
        return {
            "documents": {},
            "last_updated": None,
            "version": "1.0"
        }
    
    def _save_metadata(self):
        """Save document metadata to file."""
        self.metadata["last_updated"] = datetime.now().isoformat()
        with open(self.metadata_file, 'w') as f:
            json.dump(self.metadata, f, indent=2)
    
    def _get_file_hash(self, file_path):
        """Calculate MD5 hash of a file."""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def scan_documents(self):
        """Scan the raw documents directory and detect changes."""
        current_files = {}
        new_files = []
        modified_files = []
        removed_files = []
        
        # Scan current files
        for file_path in self.data_raw.glob("**/*.pdf"):
            file_hash = self._get_file_hash(file_path)
            rel_path = str(file_path.relative_to(self.data_raw))
            current_files[rel_path] = {
                "path": rel_path,
                "hash": file_hash,
                "size": file_path.stat().st_size,
                "modified": file_path.stat().st_mtime
            }
        
        # Compare with metadata
        metadata_files = self.metadata.get("documents", {})
        
        # Check for new or modified files
        for rel_path, file_info in current_files.items():
            if rel_path not in metadata_files:
                new_files.append(rel_path)
            elif file_info["hash"] != metadata_files[rel_path].get("hash"):
                modified_files.append(rel_path)
        
        # Check for removed files
        for rel_path in metadata_files:
            if rel_path not in current_files:
                removed_files.append(rel_path)
        
        # Update metadata
        self.metadata["documents"] = current_files
        self._save_metadata()
        
        return {
            "new_files": new_files,
            "modified_files": modified_files,
            "removed_files": removed_files,
            "total_files": len(current_files)
        }
    
    def needs_reindex(self):
        """Check if reindexing is needed based on document changes."""
        changes = self.scan_documents()
        return len(changes["new_files"]) > 0 or len(changes["modified_files"]) > 0
    
    def get_document_info(self):
        """Get information about all documents."""
        self.scan_documents()  # Refresh metadata
        return {
            "total_documents": len(self.metadata["documents"]),
            "last_updated": self.metadata["last_updated"],
            "documents": list(self.metadata["documents"].keys())
        }
    
    def add_document(self, source_path, target_name=None):
        """Add a new document to the raw directory."""
        source_path = Path(source_path)
        if not source_path.exists():
            raise FileNotFoundError(f"Source file not found: {source_path}")
        
        if target_name is None:
            target_name = source_path.name
        elif not target_name.endswith('.pdf'):
            target_name += '.pdf'
        
        target_path = self.data_raw / target_name
        
        # Check if file already exists
        if target_path.exists():
            # Create backup with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"{target_path.stem}_{timestamp}{target_path.suffix}"
            backup_path = self.data_raw / backup_name
            shutil.copy2(target_path, backup_path)
            print(f"Backed up existing file to: {backup_name}")
        
        # Copy the file
        shutil.copy2(source_path, target_path)
        print(f"Added document: {target_name}")
        
        # Update metadata
        self.scan_documents()
        
        return str(target_path)
    
    def create_version_snapshot(self, version_name):
        """Create a version snapshot of current documents."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        snapshot_dir = self.project_root / "data" / "snapshots" / f"{version_name}_{timestamp}"
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        
        # Copy all PDFs
        for pdf_file in self.data_raw.glob("*.pdf"):
            shutil.copy2(pdf_file, snapshot_dir / pdf_file.name)
        
        # Save metadata
        snapshot_meta = snapshot_dir / "metadata.json"
        with open(snapshot_meta, 'w') as f:
            json.dump(self.metadata, f, indent=2)
        
        print(f"Created snapshot: {snapshot_dir.name}")
        return str(snapshot_dir)

def main():
    """Command-line interface for document management."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Manage documents for Agentic RAG")
    parser.add_argument("--scan", action="store_true", help="Scan documents and show changes")
    parser.add_argument("--info", action="store_true", help="Show document information")
    parser.add_argument("--add", type=str, help="Add a PDF document to the system")
    parser.add_argument("--name", type=str, help="Target name for added document")
    parser.add_argument("--check-reindex", action="store_true", help="Check if reindexing is needed")
    parser.add_argument("--snapshot", type=str, help="Create version snapshot with given name")
    
    args = parser.parse_args()
    manager = DocumentManager()
    
    if args.scan:
        changes = manager.scan_documents()
        print("Document Scan Results:")
        print(f"  New files: {len(changes['new_files'])}")
        for f in changes['new_files']:
            print(f"    + {f}")
        print(f"  Modified files: {len(changes['modified_files'])}")
        for f in changes['modified_files']:
            print(f"    * {f}")
        print(f"  Removed files: {len(changes['removed_files'])}")
        for f in changes['removed_files']:
            print(f"    - {f}")
        print(f"  Total files: {changes['total_files']}")
    
    elif args.info:
        info = manager.get_document_info()
        print("Document Information:")
        print(f"  Total documents: {info['total_documents']}")
        print(f"  Last updated: {info['last_updated']}")
        print("  Documents:")
        for doc in info['documents']:
            print(f"    • {doc}")
    
    elif args.add:
        try:
            result = manager.add_document(args.add, args.name)
            print(f"Successfully added: {result}")
            print("Note: You may need to reindex by deleting data/storage/ directory")
        except Exception as e:
            print(f"Error: {e}")
    
    elif args.check_reindex:
        if manager.needs_reindex():
            print("Reindexing is needed - new or modified documents detected")
            print("Delete data/storage/ directory and restart the app")
        else:
            print("No reindexing needed - documents unchanged")
    
    elif args.snapshot:
        snapshot_path = manager.create_version_snapshot(args.snapshot)
        print(f"Created snapshot at: {snapshot_path}")
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
