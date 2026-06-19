"""Parse Python session code files using AST to extract structure and metadata."""

import ast
from dataclasses import dataclass, field


@dataclass
class FunctionInfo:
    name: str
    args: list[str]
    docstring: str = ""
    line_number: int = 0


@dataclass
class SessionCodeAnalysis:
    """Structured analysis of a session .py file."""
    imports: list[str] = field(default_factory=list)
    from_imports: list[dict] = field(default_factory=list)  # {"module": ..., "names": [...]}
    functions: list[FunctionInfo] = field(default_factory=list)
    global_variables: list[str] = field(default_factory=list)
    api_patterns: list[str] = field(default_factory=list)
    raw_code: str = ""

    @property
    def all_library_names(self) -> list[str]:
        """All imported library/module names."""
        libs = set(self.imports)
        for fi in self.from_imports:
            libs.add(fi["module"].split(".")[0])
        return sorted(libs)

    @property
    def concept_tags(self) -> list[str]:
        """Derive concept tags from imports and function names."""
        tags = set(self.all_library_names)
        for func in self.functions:
            tags.add(func.name)
        return sorted(tags)


def parse_session_code(code: str) -> SessionCodeAnalysis:
    """Parse a Python source file and extract structured metadata."""
    analysis = SessionCodeAnalysis(raw_code=code)

    try:
        tree = ast.parse(code)
    except SyntaxError:
        # If code has syntax errors, return with just raw code
        return analysis

    for node in ast.walk(tree):
        # Import statements
        if isinstance(node, ast.Import):
            for alias in node.names:
                analysis.imports.append(alias.name)

        elif isinstance(node, ast.ImportFrom):
            if node.module:
                names = [alias.name for alias in node.names]
                analysis.from_imports.append({
                    "module": node.module,
                    "names": names,
                })

    # Top-level nodes only (not nested)
    for node in ast.iter_child_nodes(tree):
        # Function definitions
        if isinstance(node, ast.FunctionDef):
            args = [arg.arg for arg in node.args.args]
            docstring = ast.get_docstring(node) or ""
            analysis.functions.append(FunctionInfo(
                name=node.name,
                args=args,
                docstring=docstring,
                line_number=node.lineno,
            ))

        # Global variable assignments
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    analysis.global_variables.append(target.id)

    # Detect API patterns
    _detect_api_patterns(code, analysis)

    return analysis


def _detect_api_patterns(code: str, analysis: SessionCodeAnalysis) -> None:
    """Detect common API/LLM patterns in the code."""
    patterns = {
        "tool_calling": ["tools", "tool_choice", "tool_calls"],
        "chat_completions": ["chat.completions.create"],
        "message_roles": ['"role"', "'role'"],
        "env_variables": ["os.getenv", "os.environ", "load_dotenv"],
        "http_requests": ["requests.get", "requests.post"],
        "json_parsing": ["json.loads", "json.dumps", ".json()"],
    }

    for pattern_name, indicators in patterns.items():
        if any(indicator in code for indicator in indicators):
            analysis.api_patterns.append(pattern_name)
