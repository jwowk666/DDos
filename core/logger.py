"""مخرجات ملونة ومهيأة"""
import sys
from datetime import datetime

RESET = "\033[0m"
BOLD = "\033[1m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
MAGENTA = "\033[35m"

class Logger:
    @staticmethod
    def _ts():
        return datetime.now().strftime("%H:%M:%S")

    @staticmethod
    def info(msg):
        print(f"{CYAN}[{Logger._ts()}] [*] {msg}{RESET}")

    @staticmethod
    def ok(msg):
        print(f"{GREEN}[{Logger._ts()}] [+] {msg}{RESET}")

    @staticmethod
    def warn(msg):
        print(f"{YELLOW}[{Logger._ts()}] [!] {msg}{RESET}")

    @staticmethod
    def fail(msg):
        print(f"{RED}[{Logger._ts()}] [-] {msg}{RESET}")

    @staticmethod
    def banner():
        print(BOLD + MAGENTA + r"""
  _ __ ___   __ _ _ __   __ _  __ _  ___ _ __ 
 | '__/ _ \ / _` | '_ \ / _` |/ _` |/ _ \ '__|
 | | | (_) | (_| | | | | (_| | (_| |  __/ |   
 |_|  \___/ \__,_|_| |_|\__,_|\__, |\___|_|   
                              |___/            
   Rate-Limit & Anti-Abuse Assessment Lab
""" + RESET)
