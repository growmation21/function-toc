# Function TOC Documentation

## Overview

Function TOC is a lightweight Python tool that analyzes Python projects and generates comprehensive table of contents files. It provides detailed information about functions, classes, their relationships, and dependencies in both CSV and Markdown formats.

## Architecture

### Core Components

#### 1. CodeAnalyzer (`src/code_analyzer.py`)

The `CodeAnalyzer` class is responsible for parsing Python files and extracting code structure information.

**Key Features:**
- AST-based parsing for accurate analysis
- Function and class detection
- Parameter and return type extraction
- Docstring parsing
- Call relationship analysis
- Multi-encoding file support (UTF-8, UTF-8-SIG, Latin-1)

**Main Classes:**
- `FunctionInfo`: Dataclass containing function metadata
- `ClassInfo`: Dataclass containing class metadata
- `CodeAnalyzer`: Main analyzer class

#### 2. TOCGenerator (`src/toc_generator.py`)

The `TOCGenerator` class handles output file generation in multiple formats.

**Key Features:**
- CSV output for machine processing
- Markdown output for human readability
- Structured data organization
- Relative path handling
- Clean docstring formatting

#### 3. Main Interface (`src/main.py`)

Provides both CLI and programmatic interfaces.

**Key Features:**
- Command-line argument parsing
- Error handling and logging
- Public API functions
- Cross-platform compatibility

## Data Models

### FunctionInfo

```python
@dataclass
class FunctionInfo:
    name: str                    # Function name
    file_path: str              # Full path to file
    line_number: int            # Line where function is defined
    docstring: Optional[str]    # Extracted docstring
    parameters: List[str]       # Function parameters
    return_type: Optional[str]  # Return type annotation
    calls: Set[str]             # Functions this function calls
    called_by: Set[str]         # Functions that call this function
    is_method: bool             # True if it's a class method
    class_name: Optional[str]   # Parent class name (if method)
```

### ClassInfo

```python
@dataclass
class ClassInfo:
    name: str                   # Class name
    file_path: str             # Full path to file
    line_number: int           # Line where class is defined
    docstring: Optional[str]   # Extracted docstring
    methods: List[str]         # List of method names
    base_classes: List[str]    # List of inherited classes
```

## Analysis Process

### 1. File Discovery

The analyzer walks through the project directory and identifies Python files (`.py` extension).

**Excluded directories:**
- Hidden directories (starting with `.`)
- `__pycache__`
- `node_modules`

### 2. AST Parsing

Each Python file is parsed using Python's `ast` module:

1. **File Reading**: Multiple encoding attempts (UTF-8, UTF-8-SIG, Latin-1)
2. **BOM Handling**: Removes Byte Order Mark if present
3. **AST Generation**: Creates Abstract Syntax Tree
4. **Node Traversal**: Visits all nodes recursively

### 3. Information Extraction

For each discovered element:

**Functions/Methods:**
- Name and location
- Parameters and return types
- Docstring extraction
- Function call identification

**Classes:**
- Name and location
- Docstring extraction
- Method enumeration
- Inheritance analysis

### 4. Relationship Analysis

After initial parsing, the analyzer performs a second pass to:
- Map function calls to their definitions
- Build dependency relationships
- Identify usage patterns

## Output Formats

### CSV Format

Structured data suitable for spreadsheet applications or data processing:

| Column | Description |
|--------|-------------|
| Type | Function, Method, or Class |
| Name | Element name |
| File | Relative file path |
| Line | Line number |
| Description | Cleaned docstring |
| Parameters | Comma-separated parameter list |
| Return Type | Return type annotation |
| Calls | Functions/methods called |
| Called By | Functions/methods that call this |
| Class | Parent class (for methods) |
| Base Classes | Inherited classes |

### Markdown Format

Human-readable documentation with:

1. **Project Summary**: File, function, and class counts
2. **Files Overview**: File-by-file breakdown
3. **Function Reference**: Comprehensive function table
4. **Class Reference**: Complete class information

## Usage Patterns

### Command Line

```bash
# Basic usage
python -m src.main /path/to/project

# Custom output location
python -m src.main /path/to/project --output ./docs --name MyProject

# Verbose logging
python -m src.main /path/to/project --verbose
```

### Programmatic

```python
# Simple function call
from src.main import analyze_project
analyze_project("/path/to/project", "./output", "ProjectName")

# Direct class usage
from src.code_analyzer import CodeAnalyzer
from src.toc_generator import TOCGenerator

analyzer = CodeAnalyzer()
analyzer.analyze_project("/path/to/project")

generator = TOCGenerator(analyzer)
generator.generate_toc("ProjectName", "./output")
```

## Performance Considerations

### Memory Usage

- **AST Storage**: Each file's AST is processed and discarded
- **Metadata Storage**: Only essential information is retained
- **Scalability**: Linear memory growth with project size

### Processing Speed

- **File I/O**: Batched file reading
- **AST Parsing**: Single-pass parsing per file
- **Relationship Analysis**: O(n²) in worst case for call mapping

### Optimization Tips

- Exclude large non-code directories
- Use specific project paths rather than entire drives
- Consider memory constraints for very large projects

## Error Handling

### File-Level Errors

- **Encoding Issues**: Multiple encoding attempts
- **Syntax Errors**: Individual file failures don't stop analysis
- **Permission Errors**: Logged and skipped

### Analysis Errors

- **AST Parsing**: Malformed Python files are skipped
- **Import Resolution**: Dynamic imports may not be detected
- **Complex Expressions**: Some call patterns may be missed

### Output Errors

- **Disk Space**: Checks available space
- **Permissions**: Handles read-only directories
- **Path Issues**: Cross-platform path handling

## Limitations

### Current Limitations

1. **Python Only**: Currently supports only Python files
2. **Static Analysis**: Cannot detect runtime behavior
3. **Dynamic Calls**: Complex dynamic function calls may be missed
4. **Decorators**: Decorator effects not analyzed
5. **Metaclasses**: Metaclass behavior not considered

### Known Issues

1. **Cross-Drive Paths**: Windows cross-drive relative paths
2. **Unicode Handling**: Some edge cases with special characters
3. **Very Large Files**: Memory usage for extremely large files

## Extension Points

### Adding Language Support

To add support for new languages:

1. Create language-specific parser in `CodeAnalyzer`
2. Implement file type detection
3. Map language constructs to `FunctionInfo`/`ClassInfo`
4. Add appropriate tests

### Custom Output Formats

To add new output formats:

1. Extend `TOCGenerator` class
2. Implement format-specific generation method
3. Add CLI options for new format
4. Update documentation

### Enhanced Analysis

For more sophisticated analysis:

1. Extend data models with additional fields
2. Implement specialized AST visitors
3. Add configuration options
4. Consider performance implications

## Troubleshooting

### Common Issues

**"No Python files found"**
- Check project path
- Verify file extensions
- Check directory permissions

**"Invalid encoding"**
- File may have unusual encoding
- Try converting to UTF-8
- Check for binary files with .py extension

**"Import errors"**
- Missing dependencies
- Virtual environment issues
- Python path problems

### Debug Mode

Enable verbose logging for detailed analysis:

```bash
python -m src.main /path/to/project --verbose
```

This provides:
- File-by-file processing status
- Error details and stack traces
- Performance timing information
- Detailed relationship mapping

---

For more information, see the README.md file or examine the source code with detailed inline documentation.
