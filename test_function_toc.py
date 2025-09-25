#!/usr/bin/env python3
"""
Test script for the Function TOC generator.
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path

# Add src to path for testing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.main import analyze_project


def test_with_sample_files():
    """Test the Function TOC generator with the provided sample files."""
    print("Testing Function TOC with sample files...")
    
    # Get the project root directory
    project_root = Path(__file__).parent
    test_files_dir = project_root / "test_files"
    output_dir = project_root / "output"
    
    if not test_files_dir.exists():
        print(f"❌ Test files directory not found: {test_files_dir}")
        return False
    
    try:
        # Analyze the test files
        analyze_project(
            project_path=str(test_files_dir),
            output_dir=str(output_dir),
            project_name="TestProject"
        )
        
        # Check if output files were created
        csv_file = output_dir / "TestProject_toc.csv"
        md_file = output_dir / "TestProject_toc.md"
        
        if csv_file.exists() and md_file.exists():
            print("✅ Test passed! Generated files:")
            print(f"   📄 {csv_file}")
            print(f"   📄 {md_file}")
            
            # Show some basic stats
            with open(csv_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                print(f"   📊 CSV contains {len(lines)-1} entries")
            
            with open(md_file, 'r', encoding='utf-8') as f:
                content = f.read()
                print(f"   📊 Markdown file is {len(content)} characters")
            
            return True
        else:
            print("❌ Test failed! Output files were not created.")
            return False
            
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        return False


def create_minimal_test():
    """Create a minimal test to verify basic functionality."""
    print("\nCreating minimal test...")
    
    # Create a temporary directory with a simple Python file
    with tempfile.TemporaryDirectory() as temp_dir:
        test_file = Path(temp_dir) / "test_module.py"
        
        # Write a simple Python file
        test_content = '''
"""Test module for Function TOC."""

def hello_world():
    """Say hello to the world."""
    print("Hello, World!")
    return "Hello, World!"

def add_numbers(a, b):
    """Add two numbers together."""
    result = calculate_sum(a, b)
    return result

def calculate_sum(x, y):
    """Calculate the sum of x and y."""
    return x + y

class Calculator:
    """A simple calculator class."""
    
    def __init__(self):
        """Initialize the calculator."""
        self.history = []
    
    def add(self, a, b):
        """Add two numbers."""
        result = add_numbers(a, b)
        self.history.append(f"{a} + {b} = {result}")
        return result
'''
        
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write(test_content)
        
        # Create output directory
        output_dir = Path(temp_dir) / "output"
        
        try:
            # Analyze the test file
            analyze_project(
                project_path=temp_dir,
                output_dir=str(output_dir),
                project_name="MinimalTest"
            )
            
            # Check results
            csv_file = output_dir / "MinimalTest_toc.csv"
            md_file = output_dir / "MinimalTest_toc.md"
            
            if csv_file.exists() and md_file.exists():
                print("✅ Minimal test passed!")
                
                # Read and display some results
                with open(csv_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    print(f"   📊 Found {len(lines)-1} functions/classes")
                
                return True
            else:
                print("❌ Minimal test failed! Output files not created.")
                return False
                
        except Exception as e:
            print(f"❌ Minimal test failed with error: {e}")
            return False


def main():
    """Run all tests."""
    print("🚀 Function TOC Test Suite")
    print("=" * 40)
    
    # Test 1: Sample files
    test1_result = test_with_sample_files()
    
    # Test 2: Minimal test
    test2_result = create_minimal_test()
    
    print("\n" + "=" * 40)
    print("📊 Test Results:")
    print(f"   Sample files test: {'✅ PASS' if test1_result else '❌ FAIL'}")
    print(f"   Minimal test:      {'✅ PASS' if test2_result else '❌ FAIL'}")
    
    if test1_result and test2_result:
        print("\n🎉 All tests passed! The Function TOC generator is working correctly.")
        return 0
    else:
        print("\n💥 Some tests failed. Please check the output above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
