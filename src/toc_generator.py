"""
Table of Contents Generator Module

This module provides functionality to generate CSV and Markdown table of contents
files from the code analysis results.
"""

import csv
import os
import logging
from typing import List, Dict, Any
from datetime import datetime
from .code_analyzer import CodeAnalyzer, FunctionInfo, ClassInfo

# Setup logging
logger = logging.getLogger(__name__)


class TOCGenerator:
    """Generates table of contents files in CSV and Markdown formats."""
    
    def __init__(self, analyzer: CodeAnalyzer):
        """
        Initialize the TOC generator.
        
        Args:
            analyzer: CodeAnalyzer instance with analyzed code
        """
        self.analyzer = analyzer
    
    def generate_toc(self, project_name: str, output_dir: str) -> None:
        """
        Generate both CSV and Markdown table of contents files.
        
        Args:
            project_name: Name of the project
            output_dir: Directory to save the output files
        """
        # Ensure output directory exists
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate CSV file
        csv_path = os.path.join(output_dir, f"{project_name}_toc.csv")
        self._generate_csv_toc(csv_path)
        
        # Generate Markdown file
        md_path = os.path.join(output_dir, f"{project_name}_toc.md")
        self._generate_markdown_toc(md_path, project_name)
        
        logger.info(f"Generated TOC files: {csv_path}, {md_path}")
    
    def _generate_csv_toc(self, output_path: str) -> None:
        """
        Generate CSV table of contents file.
        
        Args:
            output_path: Path to save the CSV file
        """
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'Type',
                'Name',
                'File',
                'Line',
                'Description',
                'Parameters',
                'Return Type',
                'Calls',
                'Called By',
                'Class',
                'Base Classes'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            # Write functions
            for func_name, func_info in self.analyzer.functions.items():
                writer.writerow({
                    'Type': 'Method' if func_info.is_method else 'Function',
                    'Name': func_info.name,
                    'File': os.path.relpath(func_info.file_path),
                    'Line': func_info.line_number,
                    'Description': self._clean_docstring(func_info.docstring),
                    'Parameters': ', '.join(func_info.parameters),
                    'Return Type': func_info.return_type or '',
                    'Calls': ', '.join(sorted(func_info.calls)),
                    'Called By': ', '.join(sorted(func_info.called_by)),
                    'Class': func_info.class_name or '',
                    'Base Classes': ''
                })
            
            # Write classes
            for class_name, class_info in self.analyzer.classes.items():
                writer.writerow({
                    'Type': 'Class',
                    'Name': class_info.name,
                    'File': os.path.relpath(class_info.file_path),
                    'Line': class_info.line_number,
                    'Description': self._clean_docstring(class_info.docstring),
                    'Parameters': '',
                    'Return Type': '',
                    'Calls': '',
                    'Called By': '',
                    'Class': '',
                    'Base Classes': ', '.join(class_info.base_classes)
                })
    
    def _generate_markdown_toc(self, output_path: str, project_name: str) -> None:
        """
        Generate Markdown table of contents file.
        
        Args:
            output_path: Path to save the Markdown file
            project_name: Name of the project
        """
        with open(output_path, 'w', encoding='utf-8') as mdfile:
            # Write header
            mdfile.write(f"# Table of Contents - {project_name}\n\n")
            mdfile.write(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # Write summary
            mdfile.write("## Summary\n\n")
            mdfile.write(f"- **Total Files**: {len(self.analyzer.get_all_python_files())}\n")
            mdfile.write(f"- **Total Functions**: {len(self.analyzer.functions)}\n")
            mdfile.write(f"- **Total Classes**: {len(self.analyzer.classes)}\n\n")
            
            # Write files overview
            mdfile.write("## Files Overview\n\n")
            for file_path in sorted(self.analyzer.get_all_python_files()):
                rel_path = os.path.relpath(file_path)
                functions = self.analyzer.get_functions_by_file(file_path)
                classes = self.analyzer.get_classes_by_file(file_path)
                
                mdfile.write(f"### {rel_path}\n\n")
                if classes:
                    mdfile.write(f"**Classes**: {len(classes)} | ")
                if functions:
                    mdfile.write(f"**Functions**: {len(functions)}")
                mdfile.write("\n\n")
                
                # Write classes in this file
                if classes:
                    mdfile.write("#### Classes\n\n")
                    for class_info in classes:
                        mdfile.write(f"- **{class_info.name}** (Line {class_info.line_number})")
                        if class_info.base_classes:
                            mdfile.write(f" - Inherits from: {', '.join(class_info.base_classes)}")
                        mdfile.write("\n")
                        if class_info.docstring:
                            mdfile.write(f"  - {self._clean_docstring(class_info.docstring)}\n")
                        if class_info.methods:
                            mdfile.write(f"  - Methods: {', '.join(class_info.methods)}\n")
                        mdfile.write("\n")
                
                # Write functions in this file
                if functions:
                    mdfile.write("#### Functions\n\n")
                    for func_info in functions:
                        func_type = "Method" if func_info.is_method else "Function"
                        mdfile.write(f"- **{func_info.name}** ({func_type}, Line {func_info.line_number})")
                        if func_info.class_name:
                            mdfile.write(f" - Class: {func_info.class_name}")
                        mdfile.write("\n")
                        
                        if func_info.docstring:
                            mdfile.write(f"  - {self._clean_docstring(func_info.docstring)}\n")
                        
                        if func_info.parameters:
                            mdfile.write(f"  - Parameters: {', '.join(func_info.parameters)}\n")
                        
                        if func_info.return_type:
                            mdfile.write(f"  - Returns: {func_info.return_type}\n")
                        
                        if func_info.calls:
                            mdfile.write(f"  - Calls: {', '.join(sorted(func_info.calls))}\n")
                        
                        if func_info.called_by:
                            mdfile.write(f"  - Called by: {', '.join(sorted(func_info.called_by))}\n")
                        
                        mdfile.write("\n")
                
                mdfile.write("---\n\n")
            
            # Write detailed function reference
            mdfile.write("## Function Reference\n\n")
            mdfile.write("| Name | Type | File | Line | Description | Parameters | Calls | Called By |\n")
            mdfile.write("|------|------|------|------|-------------|------------|-------|-----------|\n")
            
            for func_name, func_info in sorted(self.analyzer.functions.items()):
                func_type = "Method" if func_info.is_method else "Function"
                rel_path = os.path.relpath(func_info.file_path)
                description = self._clean_docstring(func_info.docstring) or "No description"
                parameters = ', '.join(func_info.parameters) if func_info.parameters else "None"
                calls = ', '.join(sorted(func_info.calls)) if func_info.calls else "None"
                called_by = ', '.join(sorted(func_info.called_by)) if func_info.called_by else "None"
                
                mdfile.write(f"| {func_info.name} | {func_type} | {rel_path} | {func_info.line_number} | {description} | {parameters} | {calls} | {called_by} |\n")
            
            # Write class reference
            if self.analyzer.classes:
                mdfile.write("\n## Class Reference\n\n")
                mdfile.write("| Name | File | Line | Description | Methods | Base Classes |\n")
                mdfile.write("|------|------|------|-------------|---------|---------------|\n")
                
                for class_name, class_info in sorted(self.analyzer.classes.items()):
                    rel_path = os.path.relpath(class_info.file_path)
                    description = self._clean_docstring(class_info.docstring) or "No description"
                    methods = ', '.join(class_info.methods) if class_info.methods else "None"
                    base_classes = ', '.join(class_info.base_classes) if class_info.base_classes else "None"
                    
                    mdfile.write(f"| {class_info.name} | {rel_path} | {class_info.line_number} | {description} | {methods} | {base_classes} |\n")
    
    def _clean_docstring(self, docstring: str) -> str:
        """
        Clean and format docstring for output.
        
        Args:
            docstring: Raw docstring
            
        Returns:
            Cleaned docstring
        """
        if not docstring:
            return ""
        
        # Remove leading/trailing whitespace and normalize line breaks
        cleaned = docstring.strip().replace('\n', ' ').replace('\r', ' ')
        
        # Remove multiple spaces
        while '  ' in cleaned:
            cleaned = cleaned.replace('  ', ' ')
        
        # Truncate if too long for CSV
        if len(cleaned) > 200:
            cleaned = cleaned[:197] + "..."
        
        return cleaned
