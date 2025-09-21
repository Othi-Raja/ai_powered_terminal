 
import os
import sys
import subprocess
import shutil
import psutil
import time
import threading
import json
import re
from pathlib import Path
from datetime import datetime
from collections import deque
import platform
import socket
import getpass

class TerminalCore:
    """Core terminal functionality with command processing"""
    
    def __init__(self):
        self.current_dir = os.getcwd()
        self.command_history = deque(maxlen=1000)
        self.environment = dict(os.environ)
        self.aliases = {
            'll': 'ls -la',
            'la': 'ls -a',
            'l': 'ls -CF',
            '..': 'cd ..',
            '...': 'cd ../..',
            'cls': 'clear',
            'dir': 'ls'
        }
        self.running = True
        self.system_monitor = SystemMonitor()
        self.ai_interpreter = AICommandInterpreter()
        
    def execute_command(self, command_line):
        """Execute a command and return the output"""
        if not command_line.strip():
            return ""
            
        # Add to history
        self.command_history.append(command_line)
        
        # Handle aliases
        parts = command_line.strip().split()
        if parts[0] in self.aliases:
            command_line = command_line.replace(parts[0], self.aliases[parts[0]], 1)
            parts = command_line.split()
        
        command = parts[0]
        args = parts[1:] if len(parts) > 1 else []
        
        try:
            # Handle AI commands
            if command == 'ai':
                return self.ai_interpreter.interpret(' '.join(args))
            
            # Built-in commands
            if hasattr(self, f'cmd_{command}'):
                return getattr(self, f'cmd_{command}')(args)
            
            # System commands
            return self.execute_system_command(command, args)
            
        except Exception as e:
            return f"Error: {str(e)}"
    
    def execute_system_command(self, command, args):
        """Execute system commands using subprocess"""
        try:
            cmd_list = [command] + args
            result = subprocess.run(
                cmd_list,
                cwd=self.current_dir,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            output = ""
            if result.stdout:
                output += result.stdout
            if result.stderr:
                output += f"Error: {result.stderr}"
            
            return output.strip()
            
        except subprocess.TimeoutExpired:
            return "Command timed out"
        except FileNotFoundError:
            return f"Command not found: {command}"
        except Exception as e:
            return f"Error executing command: {str(e)}"
    
    # Built-in Commands Implementation
    # Set your API key here
API_KEY = os.getenv('GEMINI_API_KEY')
API_URL = "https://generativelanguage.googleapis.com/v1beta2/models/gemini-2.5-flash:generateContent"
def api_nl_to_command():
    data = request.get_json()
    nl = data.get('nl', '').strip()
    if not nl:
        return jsonify({'error': 'No natural language input provided'}), 400

    headers = {
        'Authorization': f'Bearer {API_KEY}',
        'Content-Type': 'application/json',
    }

    payload = {
        'prompt': {
            'text': nl
        }
    }

    response = requests.post(API_URL, headers=headers, json=payload)
    if response.status_code == 200:
        ai_response = response.json()
        return jsonify({'commands': ai_response.get('content', '').splitlines()})
    else:
        return jsonify({'error': response.json()}), response.status_code

    def cmd_cd(self, args):
        """Change directory"""
        if not args:
            target = os.path.expanduser('~')
        elif args[0] == '-':
            # Go to previous directory (simplified)
            target = os.path.expanduser('~')
        else:
            target = args[0]
        
        try:
            if target.startswith('~'):
                target = os.path.expanduser(target)
            
            new_path = os.path.abspath(os.path.join(self.current_dir, target))
            
            if os.path.isdir(new_path):
                self.current_dir = new_path
                os.chdir(self.current_dir)
                return f"Changed directory to: {self.current_dir}"
            else:
                return f"cd: no such file or directory: {target}"
                
        except Exception as e:
            return f"cd: {str(e)}"
    
    def cmd_pwd(self, args):
        """Print working directory"""
        return self.current_dir
    
    def cmd_ls(self, args):
        """List directory contents"""
        show_hidden = '-a' in args or '--all' in args
        long_format = '-l' in args or '--long' in args
        human_readable = '-h' in args or '--human-readable' in args
        
        try:
            entries = []
            for item in os.listdir(self.current_dir):
                if not show_hidden and item.startswith('.'):
                    continue
                
                path = os.path.join(self.current_dir, item)
                stat_info = os.stat(path)
                
                if long_format:
                    # Format: permissions size date name
                    perms = self._get_permissions(stat_info.st_mode)
                    size = self._format_size(stat_info.st_size, human_readable)
                    mtime = datetime.fromtimestamp(stat_info.st_mtime).strftime('%b %d %H:%M')
                    entries.append(f"{perms} {size:>8} {mtime} {item}")
                else:
                    entries.append(item)
            
            if long_format:
                return '\n'.join(entries)
            else:
                return '  '.join(entries)
                
        except Exception as e:
            return f"ls: {str(e)}"
    
    def cmd_mkdir(self, args):
        """Create directories"""
        if not args:
            return "mkdir: missing operand"
        
        results = []
        for dirname in args:
            try:
                os.makedirs(os.path.join(self.current_dir, dirname), exist_ok=True)
                results.append(f"Created directory: {dirname}")
            except Exception as e:
                results.append(f"mkdir: cannot create directory '{dirname}': {str(e)}")
        
        return '\n'.join(results)
    
    def cmd_rm(self, args):
        """Remove files and directories"""
        if not args:
            return "rm: missing operand"
        
        recursive = '-r' in args or '-rf' in args
        force = '-f' in args or '-rf' in args
        
        # Filter out flags
        files = [arg for arg in args if not arg.startswith('-')]
        
        results = []
        for filename in files:
            try:
                filepath = os.path.join(self.current_dir, filename)
                
                if os.path.isfile(filepath):
                    os.remove(filepath)
                    results.append(f"Removed file: {filename}")
                elif os.path.isdir(filepath):
                    if recursive:
                        shutil.rmtree(filepath)
                        results.append(f"Removed directory: {filename}")
                    else:
                        results.append(f"rm: cannot remove '{filename}': Is a directory")
                else:
                    if not force:
                        results.append(f"rm: cannot remove '{filename}': No such file or directory")
                        
            except Exception as e:
                results.append(f"rm: {str(e)}")
        
        return '\n'.join(results)
    
    def cmd_touch(self, args):
        """Create empty files or update timestamps"""
        if not args:
            return "touch: missing operand"
        
        results = []
        for filename in args:
            try:
                filepath = os.path.join(self.current_dir, filename)
                Path(filepath).touch()
                results.append(f"Created/updated: {filename}")
            except Exception as e:
                results.append(f"touch: {str(e)}")
        
        return '\n'.join(results)
    
    def cmd_cat(self, args):
        """Display file contents"""
        if not args:
            return "cat: missing operand"
        
        results = []
        for filename in args:
            try:
                filepath = os.path.join(self.current_dir, filename)
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    results.append(content)
            except Exception as e:
                results.append(f"cat: {filename}: {str(e)}")
        
        return '\n'.join(results)
    
    def cmd_echo(self, args):
        """Echo arguments"""
        return ' '.join(args)
    
    def cmd_ps(self, args):
        """List running processes"""
        try:
            processes = []
            processes.append("  PID  CPU%  MEM%  NAME")
            processes.append("-" * 40)
            
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    pid = proc.info['pid']
                    name = proc.info['name'][:15]  # Truncate long names
                    cpu = proc.info['cpu_percent'] or 0
                    mem = proc.info['memory_percent'] or 0
                    
                    processes.append(f"{pid:>5} {cpu:>5.1f} {mem:>5.1f}  {name}")
                    
                    if len(processes) > 20:  # Limit output
                        break
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            return '\n'.join(processes)
            
        except Exception as e:
            return f"ps: {str(e)}"
    
    def cmd_kill(self, args):
        """Kill processes by PID"""
        if not args:
            return "kill: missing operand"
        
        results = []
        for pid_str in args:
            try:
                pid = int(pid_str)
                proc = psutil.Process(pid)
                proc.terminate()
                results.append(f"Terminated process {pid}")
            except ValueError:
                results.append(f"kill: invalid PID '{pid_str}'")
            except psutil.NoSuchProcess:
                results.append(f"kill: no such process {pid_str}")
            except psutil.AccessDenied:
                results.append(f"kill: permission denied {pid_str}")
            except Exception as e:
                results.append(f"kill: {str(e)}")
        
        return '\n'.join(results)
    
    def cmd_top(self, args):
        """Display system statistics"""
        try:
            stats = []
            stats.append("System Information")
            stats.append("=" * 50)
            
            # System info
            stats.append(f"System: {platform.system()} {platform.release()}")
            stats.append(f"Machine: {platform.machine()}")
            stats.append(f"Hostname: {socket.gethostname()}")
            stats.append(f"User: {getpass.getuser()}")
            stats.append("")
            
            # CPU info
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            stats.append(f"CPU Usage: {cpu_percent}% ({cpu_count} cores)")
            
            # Memory info
            memory = psutil.virtual_memory()
            stats.append(f"Memory: {self._format_bytes(memory.used)} / {self._format_bytes(memory.total)} ({memory.percent}%)")
            
            # Disk info
            disk = psutil.disk_usage('/')
            stats.append(f"Disk: {self._format_bytes(disk.used)} / {self._format_bytes(disk.total)} ({disk.percent}%)")
            
            # Load average (Unix-like systems)
            try:
                load_avg = os.getloadavg()
                stats.append(f"Load Average: {load_avg[0]:.2f}, {load_avg[1]:.2f}, {load_avg[2]:.2f}")
            except (OSError, AttributeError):
                pass
            
            # Process count
            process_count = len(psutil.pids())
            stats.append(f"Processes: {process_count}")
            
            return '\n'.join(stats)
            
        except Exception as e:
            return f"top: {str(e)}"
    
    def cmd_history(self, args):
        """Show command history"""
        history_lines = []
        for i, cmd in enumerate(list(self.command_history), 1):
            history_lines.append(f"{i:4d}  {cmd}")
        return '\n'.join(history_lines[-50:])  # Show last 50 commands
    
    def cmd_clear(self, args):
        """Clear the screen"""
        return "\033[2J\033[H"  # ANSI escape sequences
    
    def cmd_whoami(self, args):
        """Display current user"""
        return getpass.getuser()
    
    def cmd_date(self, args):
        """Display current date and time"""
        return datetime.now().strftime("%a %b %d %H:%M:%S %Z %Y")
    
    def cmd_uname(self, args):
        """System information"""
        info = []
        if '-a' in args or not args:
            info.append(f"{platform.system()} {socket.gethostname()} {platform.release()} {platform.version()} {platform.machine()}")
        elif '-s' in args:
            info.append(platform.system())
        elif '-r' in args:
            info.append(platform.release())
        elif '-m' in args:
            info.append(platform.machine())
        
        return ' '.join(info)
    
    def cmd_env(self, args):
        """Display environment variables"""
        if args:
            # Set environment variable
            if '=' in args[0]:
                key, value = args[0].split('=', 1)
                self.environment[key] = value
                return f"Set {key}={value}"
            else:
                # Get specific variable
                return self.environment.get(args[0], f"env: {args[0]}: not found")
        else:
            # Display all variables
            return '\n'.join([f"{k}={v}" for k, v in sorted(self.environment.items())])
    
    def cmd_which(self, args):
        """Locate a command"""
        if not args:
            return "which: missing operand"
        
        command = args[0]
        path = shutil.which(command)
        return path if path else f"which: no {command} in PATH"
    
    def cmd_help(self, args):
        """Display help information"""
        help_text = """
Available Commands:
==================

File Operations:
  ls [-l] [-a] [-h]    List directory contents
  cd [dir]             Change directory
  pwd                  Print working directory
  mkdir <dirs...>      Create directories
  rm [-r] [-f] <files> Remove files/directories
  touch <files...>     Create empty files
  cat <files...>       Display file contents

System Commands:
  ps                   List running processes
  kill <pids...>       Terminate processes
  top                  System statistics
  whoami               Current username
  date                 Current date/time
  uname [-a|-s|-r|-m]  System information
  env [VAR[=value]]    Environment variables
  which <command>      Locate command

Utility Commands:
  echo <text>          Display text
  history              Show command history
  clear                Clear screen
  help                 Show this help
  exit                 Exit terminal

AI Commands:
  ai <natural language> Execute natural language commands
    Examples:
      ai create a folder called projects
      ai list all files in the current directory
      ai find all python files
      ai delete temporary files

Built-in Features:
  - Command history (up/down arrows)
  - Tab completion
  - Aliases (ll, la, cls, etc.)
  - Environment variables
  - Process monitoring
"""
        return help_text.strip()
    
    def cmd_exit(self, args):
        """Exit the terminal"""
        self.running = False
        return "Goodbye!"
    
    # Utility methods
    
    def _get_permissions(self, mode):
        """Convert file mode to permission string"""
        permissions = ""
        
        # File type
        if os.path.stat.S_ISDIR(mode):
            permissions += "d"
        elif os.path.stat.S_ISLNK(mode):
            permissions += "l"
        else:
            permissions += "-"
        
        # Owner permissions
        permissions += "r" if mode & 0o400 else "-"
        permissions += "w" if mode & 0o200 else "-"
        permissions += "x" if mode & 0o100 else "-"
        
        # Group permissions
        permissions += "r" if mode & 0o040 else "-"
        permissions += "w" if mode & 0o020 else "-"
        permissions += "x" if mode & 0o010 else "-"
        
        # Other permissions
        permissions += "r" if mode & 0o004 else "-"
        permissions += "w" if mode & 0o002 else "-"
        permissions += "x" if mode & 0o001 else "-"
        
        return permissions
    
    def _format_size(self, size, human_readable=False):
        """Format file size"""
        if human_readable:
            return self._format_bytes(size)
        return str(size)
    
    def _format_bytes(self, bytes_val):
        """Format bytes to human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_val < 1024.0:
                return f"{bytes_val:.1f}{unit}"
            bytes_val /= 1024.0
        return f"{bytes_val:.1f}PB"


class SystemMonitor:
    """Real-time system monitoring"""
    
    def __init__(self):
        self.monitoring = False
        self.monitor_thread = None
        
    def start_monitoring(self):
        """Start system monitoring"""
        if not self.monitoring:
            self.monitoring = True
            self.monitor_thread = threading.Thread(target=self._monitor_loop)
            self.monitor_thread.daemon = True
            self.monitor_thread.start()
    
    def stop_monitoring(self):
        """Stop system monitoring"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=1)
    
    def _monitor_loop(self):
        """Monitoring loop"""
        while self.monitoring:
            time.sleep(5)
            # Monitoring logic can be expanded here
    
    def get_system_stats(self):
        """Get current system statistics"""
        try:
            stats = {
                'cpu_percent': psutil.cpu_percent(interval=1),
                'memory': psutil.virtual_memory()._asdict(),
                'disk': psutil.disk_usage('/')._asdict(),
                'processes': len(psutil.pids()),
                'uptime': time.time() - psutil.boot_time()
            }
            return stats
        except Exception as e:
            return {'error': str(e)}


class AICommandInterpreter:
    """AI-powered natural language command interpreter"""
    
    def __init__(self):
        self.patterns = {
            # File operations
            r'create (?:a )?(?:folder|directory) (?:called |named )?(.+)': 'mkdir {}',
            r'make (?:a )?(?:folder|directory) (?:called |named )?(.+)': 'mkdir {}',
            r'list (?:all )?files?(?: in (.+))?': self._handle_list_files,
            r'show (?:all )?files?(?: in (.+))?': self._handle_list_files,
            r'delete (?:the )?(?:file |folder |directory )?(.+)': 'rm -rf {}',
            r'remove (?:the )?(?:file |folder |directory )?(.+)': 'rm -rf {}',
            r'copy (.+) to (.+)': 'cp {} {}',
            r'move (.+) (?:to |into )(.+)': 'mv {} {}',
            r'rename (.+) to (.+)': 'mv {} {}',
            r'create (?:an? )?(?:empty )?file (?:called |named )?(.+)': 'touch {}',
            r'make (?:an? )?(?:empty )?file (?:called |named )?(.+)': 'touch {}',
            
            # Navigation
            r'go to (.+)': 'cd {}',
            r'change to (.+)': 'cd {}',
            r'navigate to (.+)': 'cd {}',
            r'open (.+)': 'cd {}',
            r'where am i': 'pwd',
            r'current (?:directory|location|folder)': 'pwd',
            
            # System operations
            r'show (?:running )?processes': 'ps',
            r'list (?:running )?processes': 'ps',
            r'kill process (\d+)': 'kill {}',
            r'terminate process (\d+)': 'kill {}',
            r'system (?:info|information|stats|statistics)': 'top',
            r'show system (?:info|information|stats|statistics)': 'top',
            r'who am i': 'whoami',
            r'current user': 'whoami',
            r'what time is it': 'date',
            r'current time': 'date',
            r'show date': 'date',
            
            # Search operations
            r'find (?:all )?(.+) files?': self._handle_find_files,
            r'search for (.+)': self._handle_search,
            r'locate (.+)': self._handle_search,
            
            # Content operations
            r'(?:show|display|read) (?:the )?(?:contents? of )?(.+)': 'cat {}',
            r'what(?:\'s| is) in (.+)': 'cat {}',
            
            # Help and information
            r'help': 'help',
            r'what (?:can|commands) (?:can )?(?:you do|i (?:run|use))': 'help',
            r'show (?:available )?commands': 'help',
        }
    
    def interpret(self, natural_command):
        """Interpret natural language command"""
        natural_command = natural_command.lower().strip()
        
        for pattern, action in self.patterns.items():
            match = re.search(pattern, natural_command)
            if match:
                if callable(action):
                    return action(match, natural_command)
                else:
                    # Format the command with captured groups
                    try:
                        formatted_command = action.format(*match.groups())
                        return f"Executing: {formatted_command}\n" + self._execute_interpreted_command(formatted_command)
                    except IndexError:
                        return f"Executing: {action}\n" + self._execute_interpreted_command(action)
        
        # If no pattern matches, try to extract key words
        return self._fallback_interpretation(natural_command)
    
    def _handle_list_files(self, match, original):
        """Handle file listing requests"""
        location = match.group(1) if match.group(1) else "."
        if location == "here" or location == "current directory":
            location = "."
        
        command = f"ls -la {location}" if location != "." else "ls -la"
        return f"Executing: {command}\n" + self._execute_interpreted_command(command)
    
    def _handle_find_files(self, match, original):
        """Handle find file requests"""
        file_pattern = match.group(1)
        
        # Try to determine if it's a file extension
        if not file_pattern.startswith('.') and not '*' in file_pattern:
            if file_pattern in ['python', 'py']:
                file_pattern = '*.py'
            elif file_pattern in ['text', 'txt']:
                file_pattern = '*.txt'
            elif file_pattern in ['javascript', 'js']:
                file_pattern = '*.js'
            elif file_pattern in ['html']:
                file_pattern = '*.html'
            else:
                file_pattern = f'*{file_pattern}*'
        
        command = f"find . -name '{file_pattern}' -type f"
        return f"Executing: {command}\n" + self._execute_interpreted_command(command)
    
    def _handle_search(self, match, original):
        """Handle search requests"""
        search_term = match.group(1)
        command = f"find . -name '*{search_term}*'"
        return f"Executing: {command}\n" + self._execute_interpreted_command(command)
    
    def _execute_interpreted_command(self, command):
        """Execute the interpreted command"""
        # This would typically call back to the terminal core
        # For now, return a placeholder
        return f"[Command '{command}' would be executed here]"
    
    def _fallback_interpretation(self, natural_command):
        """Fallback interpretation for unmatched commands"""
        keywords = natural_command.split()
        
        # Simple keyword matching
        if any(word in ['list', 'show', 'display'] for word in keywords):
            if any(word in ['files', 'file'] for word in keywords):
                return "Executing: ls -la\n[Directory listing would be shown here]"
        
        if any(word in ['create', 'make'] for word in keywords):
            if any(word in ['folder', 'directory'] for word in keywords):
                # Extract potential folder name
                for word in keywords:
                    if word not in ['create', 'make', 'a', 'folder', 'directory', 'called', 'named']:
                        return f"Executing: mkdir {word}\n[Directory '{word}' would be created]"
        
        return f"I'm not sure how to interpret '{natural_command}'. Try being more specific or use 'help' for available commands."


class TerminalUI:
    """Terminal User Interface"""
    
    def __init__(self):
        self.terminal_core = TerminalCore()
        self.terminal_core.system_monitor.start_monitoring()
        
    def run(self):
        """Main terminal loop"""
        print("Python Terminal v1.0")
        print("=" * 50)
        print("Type 'help' for available commands")
        print("Use 'ai <command>' for natural language processing")
        print("Press Ctrl+C to exit")
        print()
        
        try:
            while self.terminal_core.running:
                try:
                    # Display prompt
                    prompt = f"{getpass.getuser()}@python-terminal:{self._get_short_path()}$ "
                    command = input(prompt)
                    
                    if command.strip():
                        output = self.terminal_core.execute_command(command)
                        if output:
                            print(output)
                    
                except EOFError:
                    break
                except KeyboardInterrupt:
                    print("\nUse 'exit' to quit the terminal")
                    continue
                    
        except KeyboardInterrupt:
            print("\nGoodbye!")
        finally:
            self.terminal_core.system_monitor.stop_monitoring()
    
    def _get_short_path(self):
        """Get shortened path for prompt"""
        path = self.terminal_core.current_dir
        home = os.path.expanduser('~')
        
        if path.startswith(home):
            path = path.replace(home, '~', 1)
        
        # Shorten very long paths
        if len(path) > 30:
            parts = path.split('/')
            if len(parts) > 3:
                path = '/'.join(['...'] + parts[-2:])
        
        return path


def main():
    """Main entry point"""
    try:
        terminal = TerminalUI()
        terminal.run()
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()