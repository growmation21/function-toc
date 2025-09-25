"""
Code Analyzer Module

This module provides functionality to analyze Python code files and extract
function definitions, class definitions, their relationships, and dependencies.
"""

import ast
import os
import logging
from typing import Dict, List, Set, Optional, Tuple, Any
from dataclasses import dataclass, field

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class FunctionInfo:
    """Information about a function or method."""
    name: str
    file_path: str
    line_number: int
    docstring: Optional[str] = None
    parameters: List[str] = field(default_factory=list)
    return_type: Optional[str] = None
    calls: Set[str] = field(default_factory=set)  # Functions this function calls
    called_by: Set[str] = field(default_factory=set)  # Functions that call this function
    is_method: bool = False
    class_name: Optional[str] = None


@dataclass
class ClassInfo:
    """Information about a class."""
    name: str
    file_path: str
    line_number: int
    docstring: Optional[str] = None
    methods: List[str] = field(default_factory=list)
    base_classes: List[str] = field(default_factory=list)


class CodeAnalyzer:
    """Analyzes Python code files to extract function and class information."""
    
    def __init__(self):
        self.functions: Dict[str, FunctionInfo] = {}
        self.classes: Dict[str, ClassInfo] = {}
        self.file_functions: Dict[str, List[str]] = {}
        self.file_classes: Dict[str, List[str]] = {}
        
    def analyze_project(self, project_path: str) -> None:
        """
        Analyze all Python files in a project directory.
        
        Args:
            project_path: Path to the project directory
        """
        logger.info(f"Analyzing project at: {project_path}")
        
        # First pass: collect all functions and classes
        for root, dirs, files in os.walk(project_path):
            # Skip common non-code directories
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['__pycache__', 'node_modules']]
            
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    self._analyze_file(file_path)
        
        # Second pass: analyze function calls and relationships
        self._analyze_relationships()
        
        logger.info(f"Analysis complete. Found {len(self.functions)} functions and {len(self.classes)} classes.")
    
    def _analyze_file(self, file_path: str) -> None:
        """
        Analyze a single Python file.
        
        Args:
            file_path: Path to the Python file
        """
        try:
            # Try UTF-8 first, then UTF-8-SIG to handle BOM
            content = None
            for encoding in ['utf-8', 'utf-8-sig', 'latin-1']:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        content = f.read()
                    break
                except UnicodeDecodeError:
                    continue
            
            if content is None:
                logger.error(f"Could not decode file {file_path}")
                return
                
            # Remove BOM if present
            if content.startswith('\ufeff'):
                content = content[1:]
            
            tree = ast.parse(content, filename=file_path)
            
            # Initialize file tracking
            self.file_functions[file_path] = []
            self.file_classes[file_path] = []
            
            # Visit all nodes in the AST
            self._visit_node(tree, file_path)
            
        except Exception as e:
            logger.error(f"Error analyzing file {file_path}: {e}")
    
    def _visit_node(self, node: ast.AST, file_path: str, class_name: Optional[str] = None) -> None:
        """
        Visit AST nodes recursively to extract information.
        
        Args:
            node: AST node to visit
            file_path: Path to the file being analyzed
            class_name: Name of the current class (if inside a class)
        """
        if isinstance(node, ast.FunctionDef):
            self._process_function(node, file_path, class_name)
        elif isinstance(node, ast.AsyncFunctionDef):
            self._process_function(node, file_path, class_name)
        elif isinstance(node, ast.ClassDef):
            self._process_class(node, file_path)
            # Visit methods within the class
            for child in ast.iter_child_nodes(node):
                self._visit_node(child, file_path, node.name)
        else:
            # Visit all child nodes
            for child in ast.iter_child_nodes(node):
                self._visit_node(child, file_path, class_name)
    
    def _process_function(self, node: ast.FunctionDef, file_path: str, class_name: Optional[str] = None) -> None:
        """
        Process a function definition node.
        
        Args:
            node: Function definition AST node
            file_path: Path to the file
            class_name: Name of the containing class (if any)
        """
        func_name = node.name
        full_name = f"{class_name}.{func_name}" if class_name else func_name
        
        # Extract docstring
        docstring = ast.get_docstring(node)
        
        # Extract parameters
        parameters = []
        for arg in node.args.args:
            parameters.append(arg.arg)
        
        # Extract return type annotation
        return_type = None
        if node.returns:
            return_type = ast.unparse(node.returns) if hasattr(ast, 'unparse') else str(node.returns)
        
        # Extract function calls
        calls = set()
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                if isinstance(child.func, ast.Name):
                    calls.add(child.func.id)
                elif isinstance(child.func, ast.Attribute):
                    calls.add(child.func.attr)
        
        # Create function info
        func_info = FunctionInfo(
            name=func_name,
            file_path=file_path,
            line_number=node.lineno,
            docstring=docstring,
            parameters=parameters,
            return_type=return_type,
            calls=calls,
            is_method=class_name is not None,
            class_name=class_name
        )
        
        self.functions[full_name] = func_info
        self.file_functions[file_path].append(full_name)
    
    def _process_class(self, node: ast.ClassDef, file_path: str) -> None:
        """
        Process a class definition node.
        
        Args:
            node: Class definition AST node
            file_path: Path to the file
        """
        class_name = node.name
        
        # Extract docstring
        docstring = ast.get_docstring(node)
        
        # Extract base classes
        base_classes = []
        for base in node.bases:
            if isinstance(base, ast.Name):
                base_classes.append(base.id)
            elif isinstance(base, ast.Attribute):
                base_classes.append(ast.unparse(base) if hasattr(ast, 'unparse') else str(base))
        
        # Extract methods
        methods = []
        for child in node.body:
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                methods.append(child.name)
        
        # Create class info
        class_info = ClassInfo(
            name=class_name,
            file_path=file_path,
            line_number=node.lineno,
            docstring=docstring,
            methods=methods,
            base_classes=base_classes
        )
        
        self.classes[class_name] = class_info
        self.file_classes[file_path].append(class_name)
    
    def _analyze_relationships(self) -> None:
        """Analyze function call relationships."""
        for func_name, func_info in self.functions.items():
            for called_func in func_info.calls:
                # Try to find the called function in our functions
                for potential_func in self.functions:
                    if potential_func.endswith(called_func) or potential_func == called_func:
                        self.functions[potential_func].called_by.add(func_name)
    
    def get_functions_by_file(self, file_path: str) -> List[FunctionInfo]:
        """
        Get all functions defined in a specific file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            List of FunctionInfo objects
        """
        if file_path not in self.file_functions:
            return []
        
        return [self.functions[func_name] for func_name in self.file_functions[file_path]]
    
    def get_classes_by_file(self, file_path: str) -> List[ClassInfo]:
        """
        Get all classes defined in a specific file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            List of ClassInfo objects
        """
        if file_path not in self.file_classes:
            return []
        
        return [self.classes[class_name] for class_name in self.file_classes[file_path]]
    
    def get_all_python_files(self) -> List[str]:
        """
        Get list of all analyzed Python files.
        
        Returns:
            List of file paths
        """
        return list(self.file_functions.keys())
