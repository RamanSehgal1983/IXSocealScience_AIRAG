# Desktop Icon Setup for Agentic RAG

## What Has Been Created

I've successfully set up a desktop icon for your Agentic RAG application. Here's what has been created:

### 1. **Launch Scripts**
- `launch_app_simple.ps1` - PowerShell script that activates virtual environment and launches the Streamlit app
- `launch_app.bat` - Batch file wrapper for compatibility

### 2. **Desktop Shortcut**
- `Agentic RAG.lnk` - Created on your desktop (C:\Users\raman\OneDrive\Desktop\)
- Points to: `launch_app.bat`
- Working directory: Your project folder
- Icon: Book/Education icon from Windows system files

### 3. **Shortcut Creation Script**
- `create_desktop_shortcut.ps1` - Script to recreate the shortcut if needed

## How to Use

### Launching the Application
1. **Double-click** the "Agentic RAG" icon on your desktop
2. A console window will open showing startup messages
3. Your default web browser will automatically open to: http://localhost:8501
4. The Agentic RAG interface will load in your browser

### Stopping the Application
1. **Press Ctrl+C** in the console window
2. Confirm by pressing **Y** when prompted
3. The console window will close automatically

## Troubleshooting

### If the desktop icon doesn't work:
1. Run `create_desktop_shortcut.ps1` to recreate the shortcut
   ```powershell
   powershell -ExecutionPolicy Bypass -File "create_desktop_shortcut.ps1"
   ```

### If you see "Python not found" error:
- Ensure Python 3.13+ is installed and in PATH
- Verify installation: `python --version`

### If you see "Streamlit not found" error:
- The script will attempt to install Streamlit automatically in the virtual environment
- If it fails, install manually: `venv\Scripts\python.exe -m pip install streamlit`

### If you see "ModuleNotFoundError" (e.g., llama_index):
- The script now activates your virtual environment automatically
- If issues persist, install dependencies: `venv\Scripts\python.exe -m pip install -r requirements.txt`

### If you see API rate limit errors (429 errors):
- This is normal when Groq API quota is exceeded
- The app will still launch and you can use it with limited functionality
- Wait for rate limits to reset or upgrade your API plan

### If the .env file is missing:
- Ensure your `.env` file with GROQ_API_KEY is in the project directory
- The script checks for this file and warns if it's missing

## Versioning Strategy (As Discussed)

### Git-Based Versioning (Recommended)
1. **Freeze current version:**
   ```bash
   git tag v1.0-stable
   git push origin v1.0-stable
   ```

2. **Future development:**
   ```bash
   git checkout -b v2.0-development
   # Make your changes
   git commit -m "New features for v2.0"
   ```

3. **Release new version:**
   ```bash
   git checkout main
   git merge v2.0-development
   git tag v2.0-stable
   git push origin v2.0-stable
   ```

### Adding New Content to Database
1. Add new PDF files to `data/raw/` directory
2. To rebuild the index with new files:
   - Delete the `data/storage/` directory
   - Restart the application (it will rebuild automatically)

### Additional Tools Created
- `document_manager.py` - Manage PDF documents and detect changes
- `version_manager.py` - Git-based versioning management

## Files Created
- `launch_app_simple.ps1` - Main launcher script (updated to activate virtual environment)
- `launch_app.bat` - Windows batch wrapper
- `create_desktop_shortcut.ps1` - Shortcut creator
- `DESKTOP_ICON_INSTRUCTIONS.md` - This file
- `document_manager.py` - Document management tool
- `version_manager.py` - Version management tool

## Next Steps
1. Test the desktop icon by double-clicking it
2. Bookmark http://localhost:8501 in your browser for quick access
3. The app may show API rate limit errors if quota is exceeded - this is normal

**Your Agentic RAG application is now easily accessible from your desktop with a single click!**
