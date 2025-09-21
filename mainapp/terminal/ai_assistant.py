import google.generativeai as genai
import re
from typing import Optional
class AIAssistant:
    def __init__(self, api_key: str):
        if api_key:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-pro')
        else:
            self.model = None
        self.command_patterns = {
            r'create.*folder|make.*directory|mkdir': 'mkdir',
            r'copy.*file|cp ': 'cp',
            r'move.*file|mv ': 'mv',
            r'delete.*file|remove.*file|rm ': 'rm',
            r'list.*file|show.*file|ls|dir': 'ls',
            r'show.*content|display.*content|cat ': 'cat',
            r'change.*directory|go to|cd ': 'cd',
            r'current.*directory|where am i|pwd': 'pwd',
            r'find.*file|search.*file': 'find',
            r'create.*file|touch ': 'touch',
            r'system.*info|cpu|memory|processes': 'system_info'
        }
    def is_natural_language_query(self, command: str) -> bool:
        # Check if command contains natural language indicators
        natural_language_indicators = [
            'create a', 'make a', 'show me', 'list all', 'find all',
            'copy all', 'move all', 'delete all', 'remove all',
            'how do i', 'can you', 'please', 'i want to', 'i need to'
        ]
        command_lower = command.lower()
        return any(indicator in command_lower for indicator in natural_language_indicators)
    def interpret_command(self, natural_language: str) -> Optional[str]:
        if not self.model:
            return self._fallback_interpretation(natural_language)
        try:
            prompt = f"""
You are a command line interpreter. Convert the following natural language request into a specific terminal command.
Rules:
1. Only return the actual command, no explanation
2. Use standard Unix/Linux commands (ls, cd, mkdir, rm, cp, mv, cat, touch, find, grep)
3. If the request is unclear or impossible, return None
4. For file operations, use relative paths
5. For system monitoring, use: cpu, memory, processes, or disk
Natural language request: "{natural_language}"
Command:"""
            response = self.model.generate_content(prompt)
            command = response.text.strip()
            # Validate the command
            if self._is_safe_command(command):
                return command
            else:
                return None
        except Exception as e:
            print(f"AI interpretation error: {e}")
            return self._fallback_interpretation(natural_language)
    def _fallback_interpretation(self, natural_language: str) -> Optional[str]:
        """Fallback interpretation using regex patterns when Gemini is not available"""
        text = natural_language.lower()
        # Extract file/folder names
        file_match = re.search(r'(?:called|named) ["\']?(\w+)["\']?', text)
        folder_name = file_match.group(1) if file_match else None
        # Pattern matching
        for pattern, command_type in self.command_patterns.items():
            if re.search(pattern, text):
                if command_type == 'mkdir' and folder_name:
                    return f'mkdir {folder_name}'
                elif command_type == 'ls':
                    return 'ls'
                elif command_type == 'pwd':
                    return 'pwd'
                elif command_type == 'system_info':
                    if 'cpu' in text:
                        return 'cpu'
                    elif 'memory' in text:
                        return 'memory'
                    elif 'process' in text:
                        return 'processes'
                    else:
                        return 'cpu'
        return None
    def _is_safe_command(self, command: str) -> bool:
        """Check if the generated command is safe to execute"""
        if not command or command == "None":
            return False
        # List of allowed command prefixes
        safe_commands = [
            'ls', 'dir', 'cd', 'pwd', 'mkdir', 'rmdir', 'rm', 'del',
            'cp', 'copy', 'mv', 'move', 'cat', 'type', 'echo', 'touch',
            'find', 'grep', 'tree', 'whoami', 'clear', 'cls',
            'cpu', 'memory', 'processes', 'disk'
        ]
        # Dangerous commands to block
        dangerous_commands = [
            'sudo', 'su', 'chmod', 'chown', 'passwd', 'fdisk',
            'mkfs', 'dd', 'wget', 'curl', 'ssh', 'scp', 'ftp',
            'python', 'node', 'ruby', 'perl', 'bash', 'sh',
            'powershell', 'cmd', 'reboot', 'shutdown', 'halt'
        ]
        command_parts = command.split()
        if not command_parts:
            return False
        first_command = command_parts[0].lower()
        # Check if command starts with a safe command
        if not any(first_command.startswith(safe) for safe in safe_commands):
            return False
        # Check for dangerous commands
        if any(dangerous in command.lower() for dangerous in dangerous_commands):
            return False
        return True