# Function TOC - Table of Contents Generator for Python Projects

A lightweight Python tool that analyzes Python projects and generates comprehensive table of contents files listing all functions, classes, their relationships, and dependencies.

## Features

- 📊 **Comprehensive Analysis**: Analyzes all Python files in a project
- 🔍 **Function & Class Detection**: Extracts functions, methods, and classes with their metadata
- 🔗 **Relationship Mapping**: Identifies which functions call which other functions
- 📝 **Dual Output Formats**: Generates both CSV and Markdown files
- 🎯 **Detailed Information**: Includes docstrings, parameters, return types, and line numbers
- 🏗️ **Class Hierarchy**: Tracks inheritance and method relationships

## Installation

1. Clone or download this repository
2. Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### Command Line Interface

```bash
# Analyze a project
python -m src.main /path/to/your/project

# Specify output directory and project name
python -m src.main /path/to/your/project --output ./my_output --name MyProject

# Enable verbose logging
python -m src.main /path/to/your/project --verbose
```

### Programmatic Usage

```python
from src.main import analyze_project

# Analyze a project programmatically
analyze_project(
    project_path="/path/to/your/project",
    output_dir="./output",
    project_name="MyProject"
)
```

### Using the Classes Directly

```python
from src.code_analyzer import CodeAnalyzer
from src.toc_generator import TOCGenerator

# Create analyzer and analyze project
analyzer = CodeAnalyzer()
analyzer.analyze_project("/path/to/project")

# Generate table of contents
generator = TOCGenerator(analyzer)
generator.generate_toc("ProjectName", "./output")
```

## Output Files

The tool generates two files in the specified output directory:

### 1. CSV File (`{project_name}_toc.csv`)

A structured CSV file with the following columns:
- **Type**: Function, Method, or Class
- **Name**: Name of the function/class
- **File**: Relative path to the file
- **Line**: Line number where it's defined
- **Description**: Extracted from docstring
- **Parameters**: Function parameters
- **Return Type**: Return type annotation (if available)
- **Calls**: Functions/methods this item calls
- **Called By**: Functions/methods that call this item
- **Class**: Parent class (for methods)
- **Base Classes**: Inherited classes (for classes)

### 2. Markdown File (`{project_name}_toc.md`)

A well-formatted Markdown file containing:
- Project summary with file/function/class counts
- File-by-file breakdown with detailed information
- Complete function reference table
- Class reference table (if classes are present)

## Example Output

When analyzing a project, you'll get output like this:

```
INFO - Analyzing project at: /path/to/project
INFO - Analysis complete. Found 25 functions and 5 classes.
INFO - Generated TOC files: ./output/MyProject_toc.csv, ./output/MyProject_toc.md
INFO - Table of contents generation completed successfully!
```

## Project Structure

```
function-toc/
├── src/
│   ├── __init__.py           # Package initialization
│   ├── code_analyzer.py      # Core analysis logic
│   ├── toc_generator.py      # Output generation
│   └── main.py              # CLI interface
├── test_files/              # Sample files for testing
├── output/                  # Generated output files
├── requirements.txt         # Python dependencies
├── standards.md            # Development standards
└── README.md               # This file
```

## Testing

Test the tool with the provided sample files:

```bash
# Test with the included sample files
python -m src.main ./test_files --name TestProject
```

This will analyze the sample Python files in the `test_files` directory and generate:
- `./output/TestProject_toc.csv`
- `./output/TestProject_toc.md`

## Features in Detail

### Code Analysis
- **AST-based parsing**: Uses Python's Abstract Syntax Tree for accurate analysis
- **Function detection**: Finds regular functions, async functions, and methods
- **Class analysis**: Extracts class definitions, inheritance, and methods
- **Docstring extraction**: Captures and cleans documentation strings
- **Parameter analysis**: Lists function parameters and return type annotations

### Relationship Analysis
- **Function calls**: Identifies which functions call other functions
- **Dependency mapping**: Creates a network of function dependencies
- **Method relationships**: Tracks class method interactions

### Output Generation
- **CSV format**: Machine-readable format for further processing
- **Markdown format**: Human-readable documentation
- **Relative paths**: Uses relative file paths for portability
- **Clean formatting**: Handles special characters and long descriptions

## Requirements

- Python 3.7+
- ast (built-in)
- pandas
- markdown

## Contributing

1. Follow the coding standards outlined in `standards.md`
2. Add tests for new functionality
3. Update documentation as needed
4. Ensure compatibility with Python 3.7+

## License

This project is open source. See LICENSE file for details.

## Limitations

- Currently supports Python files only (`.py` extension)
- Function call analysis is based on name matching (may have false positives/negatives)
- Complex dynamic function calls may not be detected
- Decorators and metaclasses are not specifically analyzed

## Future Enhancements

- Support for other programming languages
- More sophisticated call graph analysis
- Integration with IDEs
- Web-based interface
- Dependency visualization graphs
