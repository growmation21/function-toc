# Contributing to Function TOC

Thank you for your interest in contributing to Function TOC! This document provides guidelines for contributing to the project.

## Getting Started

1. **Fork the repository** on your preferred Git platform
2. **Clone your fork** locally:
   ```bash
   git clone <your-fork-url>
   cd function-toc
   ```
3. **Set up the development environment**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Run the tests** to ensure everything works:
   ```bash
   python test_function_toc.py
   ```

## Development Guidelines

### Code Style

- Follow **PEP 8** - Style Guide for Python Code
- Use **type hints** where appropriate
- Write **comprehensive docstrings** for all functions and classes
- Keep functions focused and single-purpose
- Use meaningful variable and function names

### Project Structure

Follow the established project structure outlined in `standards.md`:

```
function-toc/
├── src/                    # Source code
│   ├── __init__.py
│   ├── code_analyzer.py    # Core analysis logic
│   ├── toc_generator.py    # Output generation
│   └── main.py            # CLI interface
├── test_files/            # Sample files for testing
├── output/                # Generated output files
├── requirements.txt       # Dependencies
└── docs/                  # Documentation
```

### Adding New Features

1. **Create a feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Follow these principles**:
   - Write tests for new functionality
   - Update documentation as needed
   - Ensure backward compatibility
   - Add appropriate error handling
   - Follow existing patterns and conventions

3. **Test thoroughly**:
   - Run the existing test suite
   - Test with various Python files
   - Verify output formats (CSV and Markdown)
   - Test edge cases and error conditions

### Code Organization

#### CodeAnalyzer (src/code_analyzer.py)
- Handles AST parsing and analysis
- Extracts function and class information
- Manages relationship mapping
- Should be language-agnostic where possible

#### TOCGenerator (src/toc_generator.py)
- Generates output files (CSV and Markdown)
- Formats data for human and machine readability
- Handles file I/O operations

#### Main Interface (src/main.py)
- Provides CLI interface
- Handles argument parsing
- Coordinates between analyzer and generator

### Testing

- **Run existing tests**: `python test_function_toc.py`
- **Test with sample files**: `python -m src.main ./test_files --name TestProject`
- **Run the demo**: `python demo.py`

#### Writing Tests

Add tests for new functionality:

```python
def test_your_feature():
    """Test description."""
    # Arrange
    # Act
    # Assert
    assert expected == actual
```

### Documentation

- Update `README.md` for user-facing changes
- Update docstrings for API changes
- Add examples for new features
- Update `standards.md` if development practices change

## Submitting Changes

1. **Ensure your code passes all tests**:
   ```bash
   python test_function_toc.py
   ```

2. **Commit with clear messages**:
   ```bash
   git add .
   git commit -m "Add feature: brief description"
   ```

3. **Push to your fork**:
   ```bash
   git push origin feature/your-feature-name
   ```

4. **Submit a pull request**:
   - Provide a clear description of changes
   - Reference any related issues
   - Include test results
   - Update documentation if needed

## Bug Reports

When reporting bugs, please include:

- **Python version** you're using
- **Operating system** and version
- **Steps to reproduce** the issue
- **Expected behavior** vs actual behavior
- **Sample files** that cause the issue (if applicable)
- **Error messages** or stack traces

## Feature Requests

For feature requests, please provide:

- **Clear description** of the feature
- **Use case** or problem it solves
- **Proposed implementation** (if you have ideas)
- **Backward compatibility** considerations

## Code Review Process

1. All submissions require code review
2. Reviewers will check for:
   - Code quality and style
   - Test coverage
   - Documentation updates
   - Performance implications
   - Security considerations

## Areas for Contribution

### High Priority
- **Support for additional languages** (JavaScript, Java, C++, etc.)
- **Improved call graph analysis** (handle decorators, metaclasses)
- **Performance optimizations** for large projects
- **Better error handling** and user feedback

### Medium Priority
- **Web-based interface** for viewing results
- **Integration with IDEs** (VS Code extension, etc.)
- **Visualization features** (dependency graphs, charts)
- **Export formats** (JSON, XML, etc.)

### Low Priority
- **Plugin system** for custom analyzers
- **Configuration files** for analysis options
- **Batch processing** for multiple projects
- **Cloud deployment** options

## Questions?

If you have questions about contributing:

1. Check the `README.md` for basic usage
2. Review existing code for patterns
3. Look at the test files for examples
4. Open an issue for discussion

## License

By contributing to Function TOC, you agree that your contributions will be licensed under the same license as the project (see LICENSE file).

---

Thank you for contributing to Function TOC! 🚀
