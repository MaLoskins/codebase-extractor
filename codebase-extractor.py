#!/usr/bin/env python3
"""
Enhanced script to generate a codebase tree representation and collect code files,
plus a reverse mode to reconstruct a codebase from a previously generated Markdown.

This script traverses directories, filters files based on configurable criteria,
and generates a comprehensive markdown file containing the directory structure
and all relevant code files.

Reverse mode parses a compatible Markdown file (the format produced by this tool)
and recreates files and folders in a target directory.
"""

import os
import sys
import argparse
from pathlib import Path


# Default configuration
DEFAULT_IGNORED_DIRS = {
    "__pycache__", "documentation", "tests", "node_modules", "venv", ".venv",
    "data", "dist", "build", ".git", "workspace", ".pytest_cache", "coverage",
    "htmlcov", ".tox", ".mypy_cache", ".idea", ".vscode", "target", "bin", "obj"
}

DEFAULT_IGNORED_FILES = {
    "package-lock.json", "yarn.lock", "requirements.txt",
    ".dockerignore", "Dockerfile",
    "LICENSE", "README.md", "CHANGELOG.md"
}

DEFAULT_IGNORED_EXTENSIONS = {
    ".csv", ".json", ".pt", ".md", ".npy", ".db", ".parquet", ".sqlite",
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".svg", ".ico", ".webp",
    ".zip", ".tar", ".gz", ".rar", ".7z", ".pdf", ".doc", ".docx",
    ".xls", ".xlsx", ".ppt", ".pptx", ".mp3", ".mp4", ".avi", ".mov",
    ".wav", ".exe", ".dll", ".so", ".dylib", ".log", ".tmp"
}

# Maximum file size to include (in bytes)
DEFAULT_MAX_FILE_SIZE = 300 * 1024  # 300 KB


class CodebaseExtractor:
    def __init__(self, ignored_dirs=None, ignored_files=None, ignored_extensions=None,
                 max_file_size=None, include_files=None, custom_ignores=None):
        self.ignored_dirs = set(ignored_dirs or DEFAULT_IGNORED_DIRS)
        self.ignored_files = set(ignored_files or DEFAULT_IGNORED_FILES)
        self.ignored_extensions = set(ignored_extensions or DEFAULT_IGNORED_EXTENSIONS)
        self.max_file_size = max_file_size or DEFAULT_MAX_FILE_SIZE
        self.include_files = set(include_files or [])

        # Add custom ignores from command line
        if custom_ignores:
            for ignore_item in custom_ignores:
                if ignore_item.startswith('.'):
                    self.ignored_extensions.add(ignore_item.lower())
                elif '.' in ignore_item:
                    self.ignored_files.add(ignore_item)
                else:
                    self.ignored_dirs.add(ignore_item)

    def should_ignore_dir(self, dirname):
        """Returns True if the directory name should be ignored."""
        return dirname in self.ignored_dirs or dirname.startswith('.')

    def should_ignore_file(self, filename, filepath):
        """
        Returns True if the file should be ignored based on name, extension,
        file size, or if a specified file list is provided and the file is not in it.
        """
        base = os.path.basename(filename)

        # Check if file is in ignored files
        if base in self.ignored_files:
            return True

        # Check for pattern matches in ignored files (e.g., test*)
        for ignored_pattern in self.ignored_files:
            if '*' in ignored_pattern:
                pattern = ignored_pattern.replace('*', '')
                if base.startswith(pattern):
                    return True

        # Ignore by file extension
        ext = os.path.splitext(filename)[1].lower()
        if ext in self.ignored_extensions:
            return True

        # Check file size
        try:
            if os.path.getsize(filepath) > self.max_file_size:
                return True
        except (OSError, IOError):
            # If we can't get file size, don't ignore based on size
            pass

        # If include_files is specified, only include files in that list
        if self.include_files and base not in self.include_files:
            return True

        return False

    def build_tree(self, current_path, prefix=""):
        """
        Recursively builds the tree representation of the directory structure,
        but only includes files that pass the ignore filters.

        Returns:
            has_allowed: True if the current directory subtree contains any allowed files.
            lines: List of strings representing the tree diagram for the subtree.
            code_files: List of file paths that have been accepted in this subtree.
        """
        lines = []
        allowed_in_subtree = False
        code_files_local = []

        try:
            items = sorted(os.listdir(current_path))
        except (OSError, PermissionError) as e:
            # Skip directories that cannot be accessed
            return False, [f"{prefix}[Permission Denied: {e}]"], []

        # Filter out directories that need to be ignored
        filtered_items = []
        for item in items:
            item_path = os.path.join(current_path, item)
            if os.path.isdir(item_path) and self.should_ignore_dir(item):
                continue
            filtered_items.append(item)

        for index, item in enumerate(filtered_items):
            item_path = os.path.join(current_path, item)
            connector = "├── " if index != len(filtered_items) - 1 else "└── "

            if os.path.isdir(item_path):
                # Recursively build the tree for the subdirectory
                has_allowed, subtree_lines, subtree_files = self.build_tree(
                    item_path,
                    prefix + ("    " if index == len(filtered_items) - 1 else "│   ")
                )
                if has_allowed:
                    lines.append(prefix + connector + item + "/")
                    lines.extend(subtree_lines)
                    allowed_in_subtree = True
                    code_files_local.extend(subtree_files)
            else:
                # It's a file
                if self.should_ignore_file(item, item_path):
                    continue
                lines.append(prefix + connector + item)
                allowed_in_subtree = True
                code_files_local.append(item_path)

        return allowed_in_subtree, lines, code_files_local

    def generate_tree(self, start_path):
        """
        Generate a tree representation of the directory structure starting at start_path.

        Returns:
            tree_str: A string with the tree diagram.
            code_files: A list of file paths that have been accepted.
        """
        _, lines, code_files = self.build_tree(start_path)
        root = os.path.abspath(start_path)
        tree_lines = [os.path.basename(root) + "/"] + lines
        tree_str = "\n".join(tree_lines)
        return tree_str, code_files

    def extract_codebase(self, directory, output_file):
        """
        Main extraction method that generates the complete codebase markdown file.
        """
        if not os.path.isdir(directory):
            raise ValueError(f"Error: '{directory}' is not a valid directory.")

        print(f"Extracting codebase from: {os.path.abspath(directory)}")
        if self.include_files:
            print(f"Including only files: {', '.join(self.include_files)}")

        tree_diagram, code_files = self.generate_tree(directory)

        if not code_files:
            print("Warning: No code files found matching the criteria.")

        # Build output content
        output_content = []
        output_content.append("# CODEBASE EXTRACTION")
        output_content.append(f"\n**Source Directory:** `{os.path.abspath(directory)}`")
        output_content.append(f"**Generated:** {self._get_timestamp()}")
        output_content.append(f"**Total Files:** {len(code_files)}")
        output_content.append("\n---\n")

        output_content.append("## Directory Structure\n")
        output_content.append("```")
        output_content.append(tree_diagram)
        output_content.append("```\n")

        output_content.append("## Code Files\n")

        for file_path in code_files:
            rel_path = os.path.relpath(file_path, directory)
            output_content.append(f"\n### 📄 {rel_path}\n")

            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    code = f.read()

                # Determine language for syntax highlighting
                ext = os.path.splitext(file_path)[1].lower()
                lang = self._get_language_from_extension(ext)

                output_content.append(f"```{lang}")
                output_content.append(code)
                output_content.append("```\n")

            except Exception as e:
                output_content.append("```")
                output_content.append(f"Error reading file: {str(e)}")
                output_content.append("```\n")

        # Write output file
        try:
            with open(output_file, "w", encoding="utf-8") as out_file:
                out_file.write("\n".join(output_content))
            print(f"✅ Codebase successfully extracted to: {os.path.abspath(output_file)}")
            print(f"📊 Total files processed: {len(code_files)}")
        except Exception as e:
            raise IOError(f"Failed to write output file '{output_file}': {str(e)}")

    def reconstruct_codebase(self, input_markdown, dest_dir, overwrite=False, only=None):
        """
        Reverse operation: parse the markdown produced by this tool and recreate files.

        Args:
            input_markdown (str): Path to a markdown file (e.g., FULL_CODEBASE.md).
            dest_dir (str): Destination directory to reconstruct into.
            overwrite (bool): If True, overwrite existing files.
            only (list[str] or None): Optional whitelist of files to reconstruct (relative paths).
        """
        md_path = Path(input_markdown)
        if not md_path.is_file():
            raise ValueError(f"Error: input markdown not found: {input_markdown}")

        dest_root = Path(dest_dir).resolve()
        dest_root.mkdir(parents=True, exist_ok=True)

        with md_path.open("r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()

        count = 0
        i = 0
        total = len(lines)

        def safe_join(root: Path, rel: str) -> Path:
            # Normalize and prevent path traversal outside dest_root
            p = (root / rel).resolve()
            if not str(p).startswith(str(root)):
                raise ValueError(f"Unsafe path detected in markdown: {rel}")
            return p

        while i < total:
            line = lines[i].rstrip("\n")
            # Match headings like: "### 📄 path/to/file.ext" or "### path/to/file.ext"
            if line.startswith("###"):
                # Extract relative path after optional emoji and spaces
                # Formats to support:
                # "### 📄 path" | "### path" | "###\t📄   path"
                after = line[3:].strip()
                if after.startswith("📄"):
                    after = after[1:].strip()
                rel_path = after

                # Next, expect a fenced code block starting with ```
                i += 1
                # skip blank lines between heading and fence
                while i < total and lines[i].strip() == "":
                    i += 1
                if i >= total or not lines[i].lstrip().startswith("```"):
                    # No code block; skip this section safely
                    continue

                # Capture opening fence (may contain language)
                i += 1
                code_lines = []
                while i < total and not lines[i].lstrip().startswith("```"):
                    code_lines.append(lines[i])
                    i += 1

                # If we reached end without closing fence, write what we have
                # If closed, skip the closing fence line
                if i < total and lines[i].lstrip().startswith("```"):
                    i += 1

                # If the block contains "Error reading file:" skip writing junk
                if code_lines and code_lines[0].lstrip().startswith("Error reading file:"):
                    continue

                # Filter by --only if provided
                if only:
                    # normalise comparison to posix-like rel strings
                    if rel_path not in only:
                        continue

                target = safe_join(dest_root, rel_path)
                target.parent.mkdir(parents=True, exist_ok=True)

                if target.exists() and not overwrite:
                    print(f"Skip (exists): {rel_path}")
                else:
                    with target.open("w", encoding="utf-8", errors="replace") as outf:
                        # Preserve original content exactly as captured
                        outf.write("".join(code_lines))
                    count += 1
            else:
                i += 1

        print(f"✅ Reconstruction complete at: {dest_root}")
        print(f"📄 Files written: {count}")

    def _get_timestamp(self):
        """Get current timestamp for the report."""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _get_language_from_extension(self, ext):
        """Map file extension to language for syntax highlighting."""
        lang_map = {
            '.py': 'python', '.js': 'javascript', '.ts': 'typescript',
            '.java': 'java', '.cpp': 'cpp', '.c': 'c', '.h': 'c',
            '.cs': 'csharp', '.php': 'php', '.rb': 'ruby',
            '.go': 'go', '.rs': 'rust', '.swift': 'swift',
            '.kt': 'kotlin', '.scala': 'scala', '.r': 'r',
            '.sql': 'sql', '.sh': 'bash', '.ps1': 'powershell',
            '.html': 'html', '.css': 'css', '.scss': 'scss',
            '.xml': 'xml', '.yaml': 'yaml', '.yml': 'yaml',
            '.toml': 'toml', '.ini': 'ini', '.conf': 'conf'
        }
        return lang_map.get(ext, '')


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Extract and compile codebase into a formatted markdown file, or reverse-reconstruct from it.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Extract
  %(prog)s ./                                    # Extract current directory to FULL_CODEBASE.md
  %(prog)s /path/to/project                      # Extract specified directory
  %(prog)s ./ -o my_code.md                      # Custom output filename
  %(prog)s ./ -i node_modules,*.log,.env         # Ignore additional items
  %(prog)s ./ --include main.py,utils.py         # Include only specific files
  %(prog)s ./ --max-size 500                     # Set max file size to 500KB

  # Reverse (reconstruct)
  %(prog)s --reverse --from FULL_CODEBASE.md --dest ./new_project
  %(prog)s --reverse --from my_code.md --dest . --overwrite
  %(prog)s --reverse --from FULL_CODEBASE.md --only app.py,src/utils/helpers.py
        """
    )

    # Primary mode: extract
    parser.add_argument(
        "directory",
        nargs="?",
        default="./",
        help="Directory to extract codebase from (default: current directory)"
    )

    parser.add_argument(
        "-o", "--output",
        default="FULL_CODEBASE.md",
        help="Output filename (default: FULL_CODEBASE.md)"
    )

    parser.add_argument(
        "-i", "--ignore",
        help="Comma-separated list of additional files/directories/extensions to ignore"
    )

    parser.add_argument(
        "--include",
        help="Comma-separated list of specific files to include (overrides normal filtering)"
    )

    parser.add_argument(
        "--max-size",
        type=int,
        default=300,
        help="Maximum file size in KB to include (default: 300)"
    )

    parser.add_argument(
        "--show-defaults",
        action="store_true",
        help="Show default ignored directories, files, and extensions"
    )

    # Reverse mode
    parser.add_argument(
        "--reverse",
        action="store_true",
        help="Reconstruct a codebase from a generated markdown file instead of extracting"
    )

    parser.add_argument(
        "--from",
        dest="reverse_from",
        default="FULL_CODEBASE.md",
        help="Markdown file to reconstruct from (default: FULL_CODEBASE.md)"
    )

    parser.add_argument(
        "--dest",
        default=".",
        help="Destination directory to reconstruct into (default: current directory)"
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing files during reconstruction"
    )

    parser.add_argument(
        "--only",
        help="Comma-separated list of relative file paths to reconstruct (whitelist)"
    )

    return parser.parse_args()


def main():
    """Main entry point."""
    try:
        args = parse_arguments()

        # Show defaults and exit
        if args.show_defaults and not args.reverse:
            print("Default ignored directories:")
            for item in sorted(DEFAULT_IGNORED_DIRS):
                print(f"  {item}")
            print("\nDefault ignored files:")
            for item in sorted(DEFAULT_IGNORED_FILES):
                print(f"  {item}")
            print("\nDefault ignored extensions:")
            for item in sorted(DEFAULT_IGNORED_EXTENSIONS):
                print(f"  {item}")
            return

        # Reverse mode takes precedence if requested
        if args.reverse:
            only_list = None
            if args.only:
                # Normalize to forward-slash relative paths, as written in markdown headings
                only_list = [p.strip().replace("\\", "/") for p in args.only.split(",") if p.strip()]
            extractor = CodebaseExtractor()  # ignore/extract settings are irrelevant for reverse
            extractor.reconstruct_codebase(
                input_markdown=args.reverse_from,
                dest_dir=args.dest,
                overwrite=args.overwrite,
                only=only_list
            )
            return

        # Normal extract mode
        # Parse custom ignores
        custom_ignores = []
        if args.ignore:
            custom_ignores = [item.strip() for item in args.ignore.split(",") if item.strip()]

        # Parse include files
        include_files = []
        if args.include:
            include_files = [item.strip() for item in args.include.split(",") if item.strip()]

        # Create extractor instance
        extractor = CodebaseExtractor(
            max_file_size=args.max_size * 1024,  # Convert KB to bytes
            include_files=include_files,
            custom_ignores=custom_ignores
        )

        # Extract codebase
        extractor.extract_codebase(args.directory, args.output)

    except KeyboardInterrupt:
        print("\n❌ Operation cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
