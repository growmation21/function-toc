#!/usr/bin/env python3
"""
Demonstration script for the Function TOC generator.

This script shows how to use the Function TOC generator both as a command-line tool
and programmatically in your own code.
"""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.main import analyze_project
from src.code_analyzer import CodeAnalyzer
from src.toc_generator import TOCGenerator


def demo_command_line():
    """Demonstrate command-line usage."""
    print("🔧 Command Line Usage Examples:")
    print("=" * 50)
    
    print("1. Basic usage:")
    print("   python -m src.main /path/to/your/project")
    print()
    
    print("2. Specify output directory and project name:")
    print("   python -m src.main /path/to/project --output ./my_output --name MyProject")
    print()
    
    print("3. Enable verbose logging:")
    print("   python -m src.main /path/to/project --verbose")
    print()
    
    print("4. Analyze the test files (try this!):")
    print("   python -m src.main ./test_files --name TestProject")
    print()


def demo_programmatic():
    """Demonstrate programmatic usage."""
    print("💻 Programmatic Usage Examples:")
    print("=" * 50)
    
    # Get the project root
    project_root = Path(__file__).parent
    test_files_dir = project_root / "test_files"
    
    if not test_files_dir.exists():
        print("❌ Test files directory not found. Skipping programmatic demo.")
        return
    
    print("📁 Analyzing test files programmatically...")
    
    try:
        # Method 1: Simple function call
        print("\n1. Using the simple analyze_project function:")
        output_dir = project_root / "demo_output"
        
        analyze_project(
            project_path=str(test_files_dir),
            output_dir=str(output_dir),
            project_name="DemoProject"
        )
        
        print(f"   ✅ Generated files in: {output_dir}")
        
        # Method 2: Using classes directly for more control
        print("\n2. Using CodeAnalyzer and TOCGenerator classes directly:")
        
        # Create analyzer
        analyzer = CodeAnalyzer()
        analyzer.analyze_project(str(test_files_dir))
        
        print(f"   📊 Found {len(analyzer.functions)} functions")
        print(f"   📊 Found {len(analyzer.classes)} classes")
        print(f"   📊 Analyzed {len(analyzer.get_all_python_files())} Python files")
        
        # Show some details
        print("\n   📋 Files analyzed:")
        for file_path in analyzer.get_all_python_files():
            rel_path = os.path.relpath(file_path)
            functions = analyzer.get_functions_by_file(file_path)
            classes = analyzer.get_classes_by_file(file_path)
            print(f"      • {rel_path}: {len(functions)} functions, {len(classes)} classes")
        
        # Generate TOC
        generator = TOCGenerator(analyzer)
        generator.generate_toc("DetailedDemo", str(output_dir))
        
        print(f"   ✅ Generated detailed TOC files in: {output_dir}")
        
        # Method 3: Access specific information
        print("\n3. Accessing specific information:")
        
        # Find a specific function
        for func_name, func_info in analyzer.functions.items():
            if "uploader" in func_name.lower():
                print(f"   🔍 Found function: {func_name}")
                print(f"      • File: {os.path.relpath(func_info.file_path)}")
                print(f"      • Line: {func_info.line_number}")
                print(f"      • Parameters: {', '.join(func_info.parameters)}")
                if func_info.calls:
                    print(f"      • Calls: {', '.join(list(func_info.calls)[:3])}...")
                break
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")


def demo_features():
    """Demonstrate key features."""
    print("🌟 Key Features:")
    print("=" * 50)
    
    features = [
        "📊 Comprehensive Analysis: Analyzes all Python files in a project",
        "🔍 Function & Class Detection: Extracts functions, methods, and classes",
        "🔗 Relationship Mapping: Identifies which functions call other functions",
        "📝 Dual Output Formats: Generates both CSV and Markdown files",
        "🎯 Detailed Information: Includes docstrings, parameters, return types",
        "🏗️ Class Hierarchy: Tracks inheritance and method relationships",
        "🛡️ Robust Parsing: Handles various file encodings including BOM",
        "⚡ Fast Processing: Uses AST for efficient code analysis"
    ]
    
    for feature in features:
        print(f"  {feature}")
    
    print()


def main():
    """Run the demonstration."""
    print("🚀 Function TOC Generator - Demonstration")
    print("=" * 60)
    print()
    
    # Show features
    demo_features()
    print()
    
    # Show command line usage
    demo_command_line()
    print()
    
    # Run programmatic demo
    demo_programmatic()
    print()
    
    print("🎉 Demo complete! Try running the commands above to see the tool in action.")
    print()
    print("📚 For more information, see:")
    print("   • README.md - Comprehensive documentation")
    print("   • test_function_toc.py - Test suite")
    print("   • src/ - Source code with detailed comments")


if __name__ == "__main__":
    main()
