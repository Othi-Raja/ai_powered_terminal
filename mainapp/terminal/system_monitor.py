import psutil
import platform
from datetime import datetime

class SystemMonitor:
    def __init__(self):
        self.system_info = {
            'platform': platform.system(),
            'platform_release': platform.release(),
            'platform_version': platform.version(),
            'architecture': platform.machine(),
            'hostname': platform.node(),
            'processor': platform.processor(),
        }
    
    def get_system_info(self, info_type):
        try:
            if info_type == 'cpu':
                return self._get_cpu_info()
            elif info_type == 'memory':
                return self._get_memory_info()
            elif info_type == 'processes':
                return self._get_process_info()
            elif info_type == 'disk':
                return self._get_disk_info()
            else:
                return "Unknown system info type"
        except Exception as e:
            return f"Error getting system info: {str(e)}"
    
    def _get_cpu_info(self):
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        cpu_freq = psutil.cpu_freq()
        
        info = f"""CPU Information:
- CPU Usage: {cpu_percent}%
- CPU Count: {cpu_count} cores
- CPU Frequency: {cpu_freq.current:.2f} MHz (max: {cpu_freq.max:.2f} MHz)
- Load Average: {psutil.getloadavg() if hasattr(psutil, 'getloadavg') else 'N/A'}
- Platform: {self.system_info['platform']} {self.system_info['platform_release']}
- Architecture: {self.system_info['architecture']}
- Processor: {self.system_info['processor']}"""
        
        return info
    
    def _get_memory_info(self):
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
        
        info = f"""Memory Information:
- Total RAM: {self._bytes_to_gb(memory.total):.2f} GB
- Available RAM: {self._bytes_to_gb(memory.available):.2f} GB
- Used RAM: {self._bytes_to_gb(memory.used):.2f} GB ({memory.percent}%)
- Free RAM: {self._bytes_to_gb(memory.free):.2f} GB

Swap Memory:
- Total Swap: {self._bytes_to_gb(swap.total):.2f} GB
- Used Swap: {self._bytes_to_gb(swap.used):.2f} GB ({swap.percent}%)
- Free Swap: {self._bytes_to_gb(swap.free):.2f} GB"""
        
        return info
    
    def _get_process_info(self):
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                processes.append(proc.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        # Sort by CPU usage
        processes.sort(key=lambda x: x['cpu_percent'] or 0, reverse=True)
        
        info = f"Running Processes (Top 15 by CPU usage):\n"
        info += f"{'PID':<8} {'Name':<20} {'CPU%':<8} {'Memory%':<10}\n"
        info += "-" * 50 + "\n"
        
        for proc in processes[:15]:
            info += f"{proc['pid']:<8} {proc['name'][:19]:<20} {proc['cpu_percent'] or 0:<8.1f} {proc['memory_percent'] or 0:<10.1f}\n"
        
        return info
    
    def _get_disk_info(self):
        disk_usage = psutil.disk_usage('/')
        disk_io = psutil.disk_io_counters()
        
        info = f"""Disk Information:
- Total Disk Space: {self._bytes_to_gb(disk_usage.total):.2f} GB
- Used Disk Space: {self._bytes_to_gb(disk_usage.used):.2f} GB ({disk_usage.used/disk_usage.total*100:.1f}%)
- Free Disk Space: {self._bytes_to_gb(disk_usage.free):.2f} GB

Disk I/O Statistics:
- Bytes Read: {self._bytes_to_gb(disk_io.read_bytes):.2f} GB
- Bytes Written: {self._bytes_to_gb(disk_io.write_bytes):.2f} GB
- Read Operations: {disk_io.read_count:,}
- Write Operations: {disk_io.write_count:,}"""
        
        # Add partition information
        partitions = psutil.disk_partitions()
        info += "\n\nDisk Partitions:\n"
        for partition in partitions:
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                info += f"- {partition.device} ({partition.fstype}): {self._bytes_to_gb(usage.total):.2f} GB\n"
            except PermissionError:
                info += f"- {partition.device}: Access Denied\n"
        
        return info
    
    def _bytes_to_gb(self, bytes_value):
        return bytes_value / (1024 ** 3)