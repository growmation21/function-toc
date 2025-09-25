# Copilot Instructions: Python Project Development with Multiple Dependencies

## 1. Introduction
This document outlines the best practices for developing, coding, and sharing a Python project that includes multiple dependencies. These guidelines ensure consistency, maintainability, and ease of collaboration among team members.

## 2. Project Structure
  ```
  function-toc/
  ├── LICENSE
  ├── README.md
  ├── requirements.txt
  ├── src/
  │   ├── __init__.py
  │   ├── main.py
  │   └── ...
  ├── output/
  │   ├── [project]_def.csv
  │   └── ...
  └── docs/
      ├── ...
  ```

## 3. Dependency Management
- **requirements.txt**:
  - List all dependencies in a `requirements.txt` file.
  - Use `pip freeze > requirements.txt` to generate this file.
  - Update `requirements.txt` when adding new packages.
- **Virtual Environments**: Always use virtual environments (`.venv`, `.virtualenv`) to manage dependencies locally.

## 4. Core Project Components
- **Python**: Programming language for source code and application functionality.

## 5. Documentation
- **README.md**: Provide a comprehensive README that includes project description, installation instructions, usage examples, and contribution guidelines.
- **Inline Documentation**: Use docstrings for functions, classes, and modules.
- **API Documentation**:
  - For complex projects, consider using tools like `Sphinx` to generate API documentation.

## 6. Security
- **Dependency Checks**: Regularly check for vulnerable dependencies using tools like `safety` or `bandit`.
  - Install `safety` via `pip install safety` and run `safety check` to identify vulnerabilities.
  - Use `bandit` for static security analysis (`pip install bandit`, then `bandit -r src/`).
- **Environment Variables**: Avoid hardcoding sensitive information. Use environment variables or a `.env` file.

## 7. Contribution Guidelines
- **Contributing.md**: Include a `CONTRIBUTING.md` file with guidelines on how to contribute to the project.
- **Code of Conduct**: Ensure there is a `CODE_OF_CONDUCT.md` outlining behavior expectations for contributors.

## 8. Additional Resources
- [PEP 8 -- Style Guide for Python Code](https://www.python.org/dev/peps/pep-0008/)
- [Git Flow Workflow](https://nvie.com/posts/a-successful-git-branching-model/)
- [Flake8 Documentation](http://flake8.pycqa.org/en/latest/)
- [Coverage.py Documentation](https://coverage.readthedocs.io/en/latest/)
- [Sphinx Documentation Generator](https://www.sphinx-doc.org/en/master/)

By following these guidelines, the development process will be more efficient and the project will maintain high standards of quality and consistency.