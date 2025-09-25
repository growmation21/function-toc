"""
Main entry point for the Function TOC generator.

This script provides a command-line interface to generate table of contents
for Python projects.
"""

import argparse
import os
import sys
import logging
from pathlib import Path

from .code_analyzer import CodeAnalyzer
from .toc_generator import TOCGenerator

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def main():
    """Main function to run the Function TOC generator."""
    parser = argparse.ArgumentParser(
        description="Generate table of contents for Python projects",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.main /path/to/project
  python -m src.main /path/to/project --output ./output --name MyProject
        """
    )
    
    parser.add_argument(
        'project_path',
        help='Path to the project directory to analyze'
    )
    
    parser.add_argument(
        '--output', '-o',
        default='./output',
        help='Output directory for generated files (default: ./output)'
    )
    
    parser.add_argument(
        '--name', '-n',
        help='Project name for output files (default: directory name)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Validate project path
    project_path = Path(args.project_path).resolve()
    if not project_path.exists():
        logger.error(f"Project path does not exist: {project_path}")
        sys.exit(1)
    
    if not project_path.is_dir():
        logger.error(f"Project path is not a directory: {project_path}")
        sys.exit(1)
    
    # Determine project name
    project_name = args.name or project_path.name
    
    # Create output directory
    output_dir = Path(args.output).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Analyzing project: {project_path}")
    logger.info(f"Project name: {project_name}")
    logger.info(f"Output directory: {output_dir}")
    
    try:
        # Analyze the project
        analyzer = CodeAnalyzer()
        analyzer.analyze_project(str(project_path))
        
        # Generate table of contents
        generator = TOCGenerator(analyzer)
        generator.generate_toc(project_name, str(output_dir))
        
        logger.info("Table of contents generation completed successfully!")
        
    except Exception as e:
        logger.error(f"Error during analysis: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


def analyze_project(project_path: str, output_dir: str = "./output", project_name: str = None) -> None:
    """
    Public function to analyze a project and generate TOC files.
    
    Args:
        project_path: Path to the project directory
        output_dir: Output directory for generated files
        project_name: Name for the project (defaults to directory name)
    """
    project_path = Path(project_path).resolve()
    
    if not project_path.exists() or not project_path.is_dir():
        raise ValueError(f"Invalid project path: {project_path}")
    
    if project_name is None:
        project_name = project_path.name
    
    # Create output directory
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Analyze the project
    analyzer = CodeAnalyzer()
    analyzer.analyze_project(str(project_path))
    
    # Generate table of contents
    generator = TOCGenerator(analyzer)
    generator.generate_toc(project_name, str(output_dir))


if __name__ == "__main__":
    main()
