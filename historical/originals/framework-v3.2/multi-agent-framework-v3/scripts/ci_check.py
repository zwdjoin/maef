#!/usr/bin/env python3
"""CI-friendly structural validation; does not execute untrusted build commands."""
import pathlib, sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from multi_agent import validate
validate(pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve())
