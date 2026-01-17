# Agentic RAG Version 2 - Development Environment

## Overview
This is the **separate development environment** for Version 2 of the Agentic RAG application. Version 1 remains intact in the `3. AgenticRAG` directory.

## Directory Structure
```
Class IX/
├── 3. AgenticRAG/          # Version 1 (Production)
│   ├── app.py             # Version 1 application
│   ├── Source/            # Version 1 source code
│   └── (all v1 files)
│
└── 4. AgenticRAG-v2/      # Version 2 (Development)
    ├── app.py             # Version 2 application
    ├── Source/            # Version 2 source code
    └── (all v2 files)
```

## Setup Instructions

### 1. Initial Setup (One-time)
```powershell
# Navigate to Version 2 directory
cd "C:\Users\raman\OneDrive\Documents\Tanishi School\Class IX\4. AgenticRAG-v2"

# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Create Desktop Shortcut
Run as **Administrator**:
```powershell
# Create Version 2 desktop shortcut
.\create_desktop_shortcut_v2.ps1
```

This will create "Agentic RAG v2" on your desktop.

## Version Management

### Git Setup (Optional)
```bash
# Initialize git (if not already done)
git init

# Add all files
git add .

# Initial commit
git commit -m "Version 2.0: Initial copy from Version 1.0"

# Create version2 branch
git checkout -b version2
```

### Working with Both Versions

| Aspect | Version 1 | Version 2 |
|--------|-----------|-----------|
| **Directory** | `3. AgenticRAG` | `4. AgenticRAG-v2` |
| **Desktop Shortcut** | "Agentic RAG" | "Agentic RAG v2" |
| **Git Branch** | `main` (v1.0.0) | `version2` |
| **Purpose** | Stable production | Development |

## Development Workflow

### Making Changes to Version 2:
1. **Open Version 2 directory** in VS Code
2. **Make your changes** to any files
3. **Test locally** using the v2 desktop shortcut
4. **Commit changes** to git
5. **When stable**, consider merging back to main (v1)

### Testing Both Versions:
- **Version 1**: Double-click "Agentic RAG" desktop icon
- **Version 2**: Double-click "Agentic RAG v2" desktop icon

## Important Notes

### Data Separation:
- **Textbooks**: Copied from v1 (shared read-only)
- **Vector Store**: Separate for v2 (will be created on first run)
- **Cache**: Separate `data/cache/` directory
- **Environment**: Separate `.env` file needed

### Configuration:
1. Copy `.env` from v1 to v2 (if needed)
2. Update API keys if necessary
3. Vector store will be rebuilt on first run

## Troubleshooting

### If v2 doesn't start:
```powershell
# Manual start from command line
cd "4. AgenticRAG-v2"
venv\Scripts\activate
streamlit run app.py
```

### If dependencies missing:
```powershell
pip install -r requirements.txt
```

### If virtual environment issues:
```powershell
# Recreate virtual environment
rmdir /s venv
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Version 2 Goals
- Enhanced UI/UX
- New features
- Performance improvements
- Bug fixes from v1

## Switching Between Versions
Simply use the appropriate desktop shortcut:
- **For stable use**: "Agentic RAG" (v1)
- **For development**: "Agentic RAG v2" (v2)

Both versions can run simultaneously on different ports if needed.
