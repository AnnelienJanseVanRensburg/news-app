# docs/conf.py
# Sphinx configuration file for the Daily News project.

import os
import sys
import django

# Add the project root to sys.path so Sphinx can find the Django
# app modules when auto-generating documentation from docstrings.
sys.path.insert(0, os.path.abspath('../..'))

# Point Django at the project settings so models and apps load
# correctly when Sphinx imports modules for autodoc.
os.environ['DJANGO_SETTINGS_MODULE'] = 'newsapp.settings'
django.setup()

# -- Project information -----------------------------------------------------
project = 'Daily News'
copyright = '2025, Annelien Janse van Rensburg'
author = 'Annelien Janse van Rensburg'
release = '1.0'

# -- General configuration ---------------------------------------------------
extensions = [
    'sphinx.ext.autodoc',    # Pull docstrings from source code
    'sphinx.ext.viewcode',   # Add links to highlighted source code
    'sphinx.ext.napoleon',   # Support Google/NumPy style docstrings
]

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

# -- Options for HTML output -------------------------------------------------
html_theme = 'alabaster'
html_static_path = ['_static']

# -- autodoc settings --------------------------------------------------------
# Show type hints in the description rather than the signature
autodoc_typehints = 'description'
