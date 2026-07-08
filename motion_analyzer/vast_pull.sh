#!/bin/bash
# Run once on Vast Jupyter terminal to get motion test files
set -e
DEST="${1:-/workspace/percfectstudios}"
if [ -d "$DEST/.git" ]; then
  cd "$DEST" && git pull origin main
else
  git clone https://github.com/nickpelectrical/percfectstudios.git "$DEST"
fi
echo "Ready:"
echo "  notebook: $DEST/motion_analyzer/jupyter_retest.ipynb"
echo "  analyzer: $DEST/motion_analyzer/percfect_motion_analyzer_v2.py"
echo "Open the notebook in Jupyter, set VIDEO_PATH, Run All."