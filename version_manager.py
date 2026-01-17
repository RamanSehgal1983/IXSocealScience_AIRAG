#!/usr/bin/env python3
"""
Version Manager for Agentic RAG
Helps manage git-based versioning for the project.
"""

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

class VersionManager:
    def __init__(self, project_root=None):
        """Initialize version manager with project path."""
        if project_root is None:
            self.project_root = Path(__file__).parent
        else:
            self.project_root = Path(project_root)
        
        # Check if git is available
        self.git_available = self._check_git()
    
    def _check_git(self):
        """Check if git is installed and available."""
        try:
            result = subprocess.run(
                ["git", "--version"],
                capture_output=True,
                text=True,
                cwd=self.project_root
            )
            return result.returncode == 0
        except FileNotFoundError:
            return False
    
    def _run_git_command(self, args, capture_output=True):
        """Run a git command and return the result."""
        if not self.git_available:
            print("Error: Git is not available. Please install Git.")
            return None
        
        try:
            result = subprocess.run(
                ["git"] + args,
                capture_output=capture_output,
                text=True,
                cwd=self.project_root
            )
            return result
        except Exception as e:
            print(f"Error running git command: {e}")
            return None
    
    def get_current_branch(self):
        """Get the current git branch."""
        result = self._run_git_command(["branch", "--show-current"])
        if result and result.returncode == 0:
            return result.stdout.strip()
        return None
    
    def get_tags(self):
        """Get all git tags."""
        result = self._run_git_command(["tag", "--list"])
        if result and result.returncode == 0:
            tags = result.stdout.strip().split('\n')
            return [tag for tag in tags if tag]
        return []
    
    def create_stable_tag(self, version=None):
        """Create a stable version tag."""
        if version is None:
            # Generate version based on date
            date_str = datetime.now().strftime("%Y%m%d")
            tags = self.get_tags()
            # Count how many tags we have for today
            today_tags = [t for t in tags if t.startswith(f"v{date_str}")]
            version = f"v{date_str}.{len(today_tags) + 1}"
        
        print(f"Creating stable tag: {version}")
        
        # Create tag
        result = self._run_git_command(["tag", version])
        if result and result.returncode == 0:
            print(f"✓ Created tag: {version}")
            
            # Try to push to remote
            push_result = self._run_git_command(["push", "origin", version])
            if push_result and push_result.returncode == 0:
                print(f"✓ Pushed tag to remote: {version}")
            else:
                print("⚠ Could not push tag to remote (may not have remote configured)")
            
            return version
        else:
            print("✗ Failed to create tag")
            return None
    
    def create_development_branch(self, version=None):
        """Create a new development branch."""
        if version is None:
            version = "dev-" + datetime.now().strftime("%Y%m%d")
        
        branch_name = f"{version}-development"
        print(f"Creating development branch: {branch_name}")
        
        # Create and checkout new branch
        result = self._run_git_command(["checkout", "-b", branch_name])
        if result and result.returncode == 0:
            print(f"✓ Created and switched to branch: {branch_name}")
            
            # Try to push to remote
            push_result = self._run_git_command(["push", "-u", "origin", branch_name])
            if push_result and push_result.returncode == 0:
                print(f"✓ Pushed branch to remote: {branch_name}")
            else:
                print("⚠ Could not push branch to remote")
            
            return branch_name
        else:
            print("✗ Failed to create branch")
            return None
    
    def switch_to_branch(self, branch_name):
        """Switch to an existing branch."""
        print(f"Switching to branch: {branch_name}")
        
        result = self._run_git_command(["checkout", branch_name])
        if result and result.returncode == 0:
            print(f"✓ Switched to branch: {branch_name}")
            return True
        else:
            print(f"✗ Failed to switch to branch: {branch_name}")
            return False
    
    def merge_to_main(self, branch_name, version_tag=None):
        """Merge a development branch to main and create a stable tag."""
        current_branch = self.get_current_branch()
        
        # Switch to main first
        print("Switching to main branch...")
        if not self.switch_to_branch("main"):
            print("Trying 'master' branch...")
            if not self.switch_to_branch("master"):
                print("✗ Could not switch to main/master branch")
                return False
        
        # Merge the development branch
        print(f"Merging {branch_name} into main...")
        result = self._run_git_command(["merge", "--no-ff", branch_name])
        if result and result.returncode == 0:
            print(f"✓ Merged {branch_name} into main")
            
            # Create stable tag
            if version_tag:
                self.create_stable_tag(version_tag)
            
            # Switch back to original branch if needed
            if current_branch and current_branch not in ["main", "master"]:
                self.switch_to_branch(current_branch)
            
            return True
        else:
            print(f"✗ Failed to merge {branch_name}")
            # Switch back to original branch
            if current_branch:
                self.switch_to_branch(current_branch)
            return False
    
    def get_status(self):
        """Get current git status."""
        print("Git Status:")
        print("-" * 40)
        
        # Current branch
        branch = self.get_current_branch()
        print(f"Current branch: {branch}")
        
        # Tags
        tags = self.get_tags()
        print(f"Total tags: {len(tags)}")
        if tags:
            print(f"Latest 5 tags: {', '.join(tags[-5:])}")
        
        # Check for uncommitted changes
        result = self._run_git_command(["status", "--porcelain"])
        if result and result.stdout.strip():
            print("⚠ Uncommitted changes detected")
        else:
            print("✓ Working directory clean")
        
        print("-" * 40)

def main():
    """Command-line interface for version management."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Manage versioning for Agentic RAG")
    parser.add_argument("--status", action="store_true", help="Show current git status")
    parser.add_argument("--create-tag", type=str, nargs="?", const="", help="Create stable version tag")
    parser.add_argument("--create-dev", type=str, nargs="?", const="", help="Create development branch")
    parser.add_argument("--switch", type=str, help="Switch to a branch")
    parser.add_argument("--merge", type=str, help="Merge development branch to main")
    parser.add_argument("--tag-merge", type=str, help="Tag name for merge operation")
    parser.add_argument("--list-tags", action="store_true", help="List all tags")
    parser.add_argument("--list-branches", action="store_true", help="List all branches")
    
    args = parser.parse_args()
    manager = VersionManager()
    
    if not manager.git_available:
        print("Git is not available. Please install Git to use version management.")
        print("Download from: https://git-scm.com/downloads")
        return
    
    if args.status:
        manager.get_status()
    
    elif args.create_tag is not None:
        version = args.create_tag if args.create_tag else None
        manager.create_stable_tag(version)
    
    elif args.create_dev is not None:
        version = args.create_dev if args.create_dev else None
        manager.create_development_branch(version)
    
    elif args.switch:
        manager.switch_to_branch(args.switch)
    
    elif args.merge:
        manager.merge_to_main(args.merge, args.tag_merge)
    
    elif args.list_tags:
        tags = manager.get_tags()
        print("Git Tags:")
        for tag in tags:
            print(f"  • {tag}")
    
    elif args.list_branches:
        result = manager._run_git_command(["branch", "-a"])
        if result:
            print("Git Branches:")
            print(result.stdout)
    
    else:
        parser.print_help()
        print("\nExample workflow:")
        print("  1. python version_manager.py --create-tag v1.0  # Freeze current version")
        print("  2. python version_manager.py --create-dev v2.0  # Start v2.0 development")
        print("  3. Make your changes...")
        print("  4. python version_manager.py --merge v2.0-development --tag-merge v2.0")

if __name__ == "__main__":
    main()
