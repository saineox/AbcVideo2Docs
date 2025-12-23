"""
Text utilities for deduplication, command detection, and formatting.
"""

import re
import logging
from difflib import SequenceMatcher

logger = logging.getLogger("VideoDocs")

# Common command patterns for Linux/Unix/DevOps systems
COMMAND_PATTERNS = [
    r'^\s*\$\s+(.+)$',                    # $ command
    r'^\s*#\s+(.+)$',                     # # command (root)
    r'^\s*>\s+(.+)$',                     # > prompt
    r'^\s*\[.*@.*\]\s*[$#]\s+(.+)$',      # [user@host]$ command
    r'^\s*root@.*:\s*#\s+(.+)$',          # root@host:# command
    r'^\s*\w+@\w+:.*\$\s+(.+)$',          # user@host:path$ command
    r'^\s*\([\w-]+\)\s*\$\s+(.+)$',       # (venv)$ command
    r'^\s*bash-[\d.]+[$#]\s+(.+)$',       # bash-5.1$ command
    r'^\s*sh-[\d.]+[$#]\s+(.+)$',         # sh-4.4$ command
    r'^\s*%\s+(.+)$',                     # % prompt (zsh)
    r'^\s*>>>\s+(.+)$',                   # >>> Python REPL
]

# Comprehensive DevOps command keywords
COMMAND_KEYWORDS = [
    # Package Managers
    'sudo', 'apt', 'apt-get', 'yum', 'dnf', 'pacman', 'zypper', 'brew', 'snap', 'flatpak',
    
    # Kubernetes
    'kubectl', 'kubeadm', 'kubelet', 'minikube', 'kind', 'k3s', 'k9s',
    'kustomize', 'kubens', 'kubectx', 'stern', 'lens',
    
    # Docker & Containers
    'docker', 'docker-compose', 'podman', 'buildah', 'skopeo', 'crictl', 'ctr', 'nerdctl',
    'containerd', 'runc',
    
    # OpenShift
    'oc', 'odo', 'openshift', 'crc',
    
    # Helm & Charts
    'helm', 'helmfile', 'chart',
    
    # CI/CD - Jenkins
    'jenkins', 'jenkins-cli', 'java', 'mvn', 'maven', 'gradle',
    
    # Infrastructure as Code
    'terraform', 'terragrunt', 'pulumi', 'crossplane',
    'ansible', 'ansible-playbook', 'ansible-galaxy', 'ansible-vault',
    'puppet', 'chef', 'salt', 'saltstack',
    
    # Cloud CLIs
    'aws', 'az', 'gcloud', 'eksctl', 'aks', 'gke', 'ibmcloud', 'doctl', 'linode-cli',
    
    # GitOps & Version Control
    'git', 'gh', 'gitlab', 'argocd', 'flux', 'fluxctl',
    
    # Programming & Build
    'npm', 'yarn', 'pnpm', 'pip', 'pip3', 'python', 'python3', 'node', 'go', 'cargo', 'rustc',
    'make', 'cmake', 'gcc', 'g++', 'clang', 'javac',
    
    # Networking
    'curl', 'wget', 'ssh', 'scp', 'rsync', 'sftp', 'nc', 'netcat', 'nmap', 'tcpdump',
    'ifconfig', 'ip', 'netstat', 'ss', 'ping', 'traceroute', 'dig', 'nslookup', 'host',
    'iptables', 'firewall-cmd', 'ufw',
    
    # Linux System
    'systemctl', 'service', 'journalctl', 'dmesg', 'lsof', 'strace', 'ltrace',
    'ps', 'top', 'htop', 'kill', 'pkill', 'killall', 'nice', 'renice', 'nohup',
    'free', 'df', 'du', 'lsblk', 'fdisk', 'mount', 'umount',
    'useradd', 'userdel', 'usermod', 'groupadd', 'passwd', 'chage',
    
    # File Operations
    'ls', 'cd', 'pwd', 'cat', 'grep', 'egrep', 'fgrep', 'awk', 'sed', 'cut', 'sort', 'uniq',
    'find', 'xargs', 'locate', 'which', 'whereis', 'file', 'stat',
    'chmod', 'chown', 'chgrp', 'mkdir', 'rmdir', 'rm', 'mv', 'cp', 'ln', 'touch',
    'head', 'tail', 'less', 'more', 'wc', 'diff', 'patch', 'tee',
    'tar', 'gzip', 'gunzip', 'bzip2', 'xz', 'zip', 'unzip', '7z',
    
    # Text Editors
    'vim', 'vi', 'nano', 'emacs', 'code', 'nvim', 'neovim',
    
    # Monitoring & Logging
    'prometheus', 'grafana', 'elk', 'logstash', 'kibana', 'elasticsearch',
    'fluentd', 'fluent-bit', 'loki', 'promtail',
    
    # Secrets & Security
    'vault', 'gpg', 'openssl', 'ssh-keygen', 'ssh-copy-id', 'sshpass',
    
    # Database
    'mysql', 'psql', 'mongo', 'mongosh', 'redis-cli', 'sqlite3',
    
    # Misc DevOps
    'envsubst', 'jq', 'yq', 'base64', 'md5sum', 'sha256sum', 'watch', 'crontab', 'at',
    'export', 'source', 'env', 'printenv', 'set', 'unset', 'alias', 'echo', 'printf',
]

# Filler words to filter from transcription
FILLER_WORDS = [
    'um', 'uh', 'eh', 'ah', 'hmm', 'mm', 'mhm',
    'like', 'you know', 'i mean', 'actually', 'basically',
    'so', 'okay', 'ok', 'right', 'well',
]


class TextDeduplicator:
    def __init__(self, similarity_threshold=0.90):
        self.similarity_threshold = similarity_threshold
        self.previous_text = None
        
    def is_duplicate(self, text):
        """
        Check if text is duplicate of previous.
        Returns (is_duplicate: bool, similarity: float)
        """
        if not text or not text.strip():
            return False, 0.0
            
        text = text.strip().lower()
        
        if self.previous_text is None:
            self.previous_text = text
            return False, 0.0
        
        similarity = SequenceMatcher(None, self.previous_text, text).ratio()
        is_dup = similarity >= self.similarity_threshold
        
        self.previous_text = text
        return is_dup, similarity
    
    def reset(self):
        self.previous_text = None


class CommandDetector:
    def __init__(self):
        self.detected_commands = []
        
    def extract_commands(self, text):
        """
        Extract commands from text.
        Returns list of detected commands.
        """
        if not text:
            return []
            
        commands = []
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Check against patterns
            for pattern in COMMAND_PATTERNS:
                match = re.match(pattern, line)
                if match:
                    cmd = match.group(1).strip() if match.groups() else line
                    if cmd and len(cmd) > 2:
                        commands.append(cmd)
                        self.detected_commands.append(cmd)
                    break
            else:
                # Check if line contains command keywords
                words = line.lower().split()
                if words and words[0] in COMMAND_KEYWORDS:
                    commands.append(line)
                    self.detected_commands.append(line)
        
        return commands
    
    def get_all_commands(self):
        """Return all detected commands."""
        return list(set(self.detected_commands))
    
    def reset(self):
        self.detected_commands = []


class TranscriptionFilter:
    def __init__(self, min_words=3):
        self.min_words = min_words
        
    def filter_text(self, text):
        """
        Filter out noise from transcription.
        Returns cleaned text or empty string if too short/noisy.
        """
        if not text:
            return ""
            
        text = text.strip()
        
        # Check word count
        words = text.split()
        if len(words) < self.min_words:
            return ""
        
        # Check if mostly filler words
        meaningful_words = [w for w in words if w.lower() not in FILLER_WORDS]
        if len(meaningful_words) < self.min_words:
            return ""
        
        return text


def get_text_deduplicator(threshold=0.90):
    return TextDeduplicator(similarity_threshold=threshold)

def get_command_detector():
    return CommandDetector()

def get_transcription_filter(min_words=3):
    return TranscriptionFilter(min_words=min_words)
