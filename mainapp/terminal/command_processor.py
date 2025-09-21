import os
import subprocess
import shlex
import platform
from pathlib import Path
import shutil
import glob
class CommandProcessor:
    def __init__(self):
        self.current_directory = os.getcwd()
        self.command_history = []
        self.built_in_commands = {
            'cd': self._cd,
            'pwd': self._pwd,
            'ls': self._ls,
            'dir': self._ls,  # Windows equivalent
            'mkdir': self._mkdir,
            'rmdir': self._rmdir,
            'rm': self._rm,
            'del': self._rm,  # Windows equivalent
            'cp': self._cp,
            'copy': self._cp,  # Windows equivalent
            'mv': self._mv,
            'move': self._mv,  # Windows equivalent
            'cat': self._cat,
            'type': self._cat,  # Windows equivalent
            'echo': self._echo,
            'touch': self._touch,
            'find': self._find,
            'grep': self._grep,
            'tree': self._tree,
            'whoami': self._whoami,
            'clear': self._clear,
            'cls': self._clear,  # Windows equivalent
            'exit': self._exit,
            'help': self._help
        }
    def execute_command(self, command):
        self.command_history.append(command)
        if not command.strip():
            return {'output': '', 'error': False}
        parts = shlex.split(command)
        cmd = parts[0].lower()
        args = parts[1:] if len(parts) > 1 else []
        try:
            if cmd in self.built_in_commands:
                output = self.built_in_commands[cmd](args)
                return {'output': output, 'error': False}
            else:
                # Try to execute as system command
                return self._execute_system_command(command)
        except Exception as e:
            return {'output': f'Error: {str(e)}', 'error': True}
    def _execute_system_command(self, command):
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=self.current_directory,
                capture_output=True,
                text=True,
                timeout=30
            )
            output = result.stdout
            if result.stderr:
                output += f"\nError: {result.stderr}"
            return {
                'output': output or 'Command executed successfully',
                'error': result.returncode != 0
            }
        except subprocess.TimeoutExpired:
            return {'output': 'Command timed out', 'error': True}
        except Exception as e:
            return {'output': f'Command not found: {str(e)}', 'error': True}
    def _cd(self, args):
        if not args:
            path = os.path.expanduser('~')
        else:
            path = args[0]
        try:
            new_path = os.path.abspath(os.path.join(self.current_directory, path))
            if os.path.isdir(new_path):
                self.current_directory = new_path
                os.chdir(new_path)
                return f'Changed directory to: {new_path}'
            else:
                return f'Directory not found: {path}'
        except Exception as e:
            return f'Error changing directory: {str(e)}'
    def _pwd(self, args):
        return self.current_directory
    def _ls(self, args):
        try:
            path = args[0] if args else self.current_directory
            items = os.listdir(path)
            result = []
            for item in sorted(items):
                item_path = os.path.join(path, item)
                if os.path.isdir(item_path):
                    result.append(f'{item}/')
                else:
                    size = os.path.getsize(item_path)
                    result.append(f'{item} ({size} bytes)')
            return '\n'.join(result) if result else 'Directory is empty'
        except Exception as e:
            return f'Error listing directory: {str(e)}'
    def _mkdir(self, args):
        if not args:
            return 'Usage: mkdir <directory_name>'
        try:
            for dir_name in args:
                os.makedirs(os.path.join(self.current_directory, dir_name), exist_ok=True)
            return f'Created directories: {", ".join(args)}'
        except Exception as e:
            return f'Error creating directory: {str(e)}'
    def _rmdir(self, args):
        if not args:
            return 'Usage: rmdir <directory_name>'
        try:
            for dir_name in args:
                path = os.path.join(self.current_directory, dir_name)
                os.rmdir(path)
            return f'Removed directories: {", ".join(args)}'
        except Exception as e:
            return f'Error removing directory: {str(e)}'
    def _rm(self, args):
        if not args:
            return 'Usage: rm <file_name> or rm -r <directory_name>'
        try:
            recursive = '-r' in args or '-rf' in args
            files_to_remove = [arg for arg in args if not arg.startswith('-')]
            for file_name in files_to_remove:
                path = os.path.join(self.current_directory, file_name)
                if os.path.isfile(path):
                    os.remove(path)
                elif os.path.isdir(path) and recursive:
                    shutil.rmtree(path)
                else:
                    return f'Cannot remove {file_name}: not a file or use -r for directories'
            return f'Removed: {", ".join(files_to_remove)}'
        except Exception as e:
            return f'Error removing files: {str(e)}'
    def _cp(self, args):
        if len(args) < 2:
            return 'Usage: cp <source> <destination>'
        try:
            source = os.path.join(self.current_directory, args[0])
            dest = os.path.join(self.current_directory, args[1])
            if os.path.isfile(source):
                shutil.copy2(source, dest)
            elif os.path.isdir(source):
                shutil.copytree(source, dest)
            else:
                return f'Source not found: {args[0]}'
            return f'Copied {args[0]} to {args[1]}'
        except Exception as e:
            return f'Error copying: {str(e)}'
    def _mv(self, args):
        if len(args) < 2:
            return 'Usage: mv <source> <destination>'
        try:
            source = os.path.join(self.current_directory, args[0])
            dest = os.path.join(self.current_directory, args[1])
            shutil.move(source, dest)
            return f'Moved {args[0]} to {args[1]}'
        except Exception as e:
            return f'Error moving: {str(e)}'
    def _cat(self, args):
        if not args:
            return 'Usage: cat <file_name>'
        try:
            file_path = os.path.join(self.current_directory, args[0])
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            return f'Error reading file: {str(e)}'
    def _echo(self, args):
        return ' '.join(args)
    def _touch(self, args):
        if not args:
            return 'Usage: touch <file_name>'
        try:
            for file_name in args:
                file_path = os.path.join(self.current_directory, file_name)
                Path(file_path).touch()
            return f'Created files: {", ".join(args)}'
        except Exception as e:
            return f'Error creating files: {str(e)}'
    def _find(self, args):
        if not args:
            return 'Usage: find <pattern>'
        try:
            pattern = args[0]
            matches = []
            for root, dirs, files in os.walk(self.current_directory):
                for file in files:
                    if pattern in file:
                        matches.append(os.path.join(root, file))
            return '\n'.join(matches) if matches else 'No matches found'
        except Exception as e:
            return f'Error searching: {str(e)}'
    def _grep(self, args):
        if len(args) < 2:
            return 'Usage: grep <pattern> <file>'
        try:
            pattern = args[0]
            file_path = os.path.join(self.current_directory, args[1])
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            matches = [line.strip() for line in lines if pattern in line]
            return '\n'.join(matches) if matches else 'No matches found'
        except Exception as e:
            return f'Error searching file: {str(e)}'
    def _tree(self, args):
        try:
            path = args[0] if args else self.current_directory
            result = []
            def build_tree(dir_path, prefix=""):
                items = sorted(os.listdir(dir_path))
                for i, item in enumerate(items):
                    item_path = os.path.join(dir_path, item)
                    is_last = i == len(items) - 1
                    current_prefix = "└── " if is_last else "├── "
                    result.append(f"{prefix}{current_prefix}{item}")
                    if os.path.isdir(item_path):
                        extension = "    " if is_last else "│   "
                        build_tree(item_path, prefix + extension)
            result.append(f"{path}/")
            build_tree(path)
            return '\n'.join(result)
        except Exception as e:
            return f'Error generating tree: {str(e)}'
    def _whoami(self, args):
        return os.getlogin()
    def _clear(self, args):
        return 'CLEAR_SCREEN'
    def _exit(self, args):
        return 'EXIT_TERMINAL'
    def _help(self, args):
        help_text = """
Available Commands:
- cd <path>: Change directory
- pwd: Print working directory
- ls/dir: List directory contents
- mkdir <name>: Create directory
- rmdir <name>: Remove directory
- rm/del <file>: Remove file (-r for directories)
- cp/copy <src> <dst>: Copy file or directory
- mv/move <src> <dst>: Move file or directory
- cat/type <file>: Display file contents
- echo <text>: Display text
- touch <file>: Create empty file
- find <pattern>: Find files matching pattern
- grep <pattern> <file>: Search for pattern in file
- tree: Display directory tree
- whoami: Display current user
- clear/cls: Clear screen
- help: Show this help
- cpu/memory/processes/disk: System monitoring
- ai: <natural language>: AI-powered command interpretation
Examples:
- ai: create a folder called test
- ai: copy all txt files to backup folder
- ai: show me the contents of config.py
        """
        return help_text
    def get_history(self):
        return self.command_history[-50:]  # Return last 50 commands
    def get_suggestions(self, partial_command):
        suggestions = []
        for cmd in self.built_in_commands.keys():
            if cmd.startswith(partial_command.lower()):
                suggestions.append(cmd)
        # Add file/directory suggestions
        try:
            if '/' in partial_command or '\\' in partial_command:
                path_parts = partial_command.replace('\\', '/').split('/')
                partial_name = path_parts[-1]
                dir_path = '/'.join(path_parts[:-1]) or self.current_directory
            else:
                partial_name = partial_command
                dir_path = self.current_directory
            if os.path.isdir(dir_path):
                for item in os.listdir(dir_path):
                    if item.lower().startswith(partial_name.lower()):
                        suggestions.append(item)
        except:
            pass
        return suggestions[:10]  # Return top 10 suggestions