#!/usr/bin/env bash
set -euo pipefail

python --version
python -m pip --version
python -m pip install --no-build-isolation --editable .
python -m unittest discover -s tests -v
