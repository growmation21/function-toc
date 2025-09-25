"""
Function TOC - Table of Contents Generator for Code Projects

This package provides functionality to analyze Python code files and generate
a comprehensive table of contents with function definitions, dependencies,
and usage relationships.
"""

__version__ = "1.0.0"
__author__ = "Function TOC Team"

from .code_analyzer import CodeAnalyzer
from .toc_generator import TOCGenerator

__all__ = ["CodeAnalyzer", "TOCGenerator"]
