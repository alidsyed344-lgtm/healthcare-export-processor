#!/bin/bash
# Setup script for Mock Export Challenge

set -e

echo "============================================"
echo "Mock Export Challenge - Setup Script"
echo "============================================"
echo ""

# Check if we're in the right directory
if [ ! -f "pyproject.toml" ]; then
    echo "ERROR: pyproject.toml not found!"
    echo "Please run this script from the project root directory."
    exit 1
fi

echo "✓ Found pyproject.toml"

# Check if src/cli exists
if [ ! -d "src/cli" ]; then
    echo "ERROR: src/cli directory not found!"
    exit 1
fi

echo "✓ Found src/cli directory"

# Backup existing files
echo ""
echo "Creating backups of existing files..."
if [ -f "src/cli/main.py" ]; then
    cp src/cli/main.py src/cli/main.py.backup
    echo "  - Backed up src/cli/main.py"
fi

# You should have downloaded these files:
# - cli_main.py (the new implementation)
# - cli___init__.py (the new __init__.py)
# - test_solution.py (the tests)

if [ ! -f "cli_main.py" ]; then
    echo ""
    echo "ERROR: cli_main.py not found!"
    echo "Please download the files from the outputs folder first."
    echo ""
    echo "Expected files in current directory:"
    echo "  - cli_main.py"
    echo "  - cli___init__.py"
    echo "  - test_solution.py"
    exit 1
fi

echo ""
echo "Copying new implementation files..."

# Copy main implementation
cp cli_main.py src/cli/main.py
echo "  ✓ Copied cli_main.py → src/cli/main.py"

# Copy __init__.py
cp cli___init__.py src/cli/__init__.py
echo "  ✓ Copied cli___init__.py → src/cli/__init__.py"

# Copy tests
cp test_solution.py test_solution.py
echo "  ✓ Copied test_solution.py → test_solution.py"

echo ""
echo "============================================"
echo "Setup complete!"
echo "============================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Start the server (in one terminal):"
echo "   uv run server"
echo ""
echo "2. Run the CLI (in another terminal):"
echo "   uv run cli demo > demo.json"
echo "   uv run cli small > small.json"
echo "   uv run cli large > large.json"
echo ""
echo "3. Run tests:"
echo "   python3 test_solution.py"
echo ""
echo "4. Verify outputs:"
echo "   python3 -m json.tool demo.json | head -20"
echo ""