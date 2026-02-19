#!/usr/bin/env python3
"""
Hardware-Diagnose für Offenes Leuchten
Prüft ob dein System für qwen2.5 geeignet ist
"""

import subprocess
import sys
import os
import json
from pathlib import Path

class Colors:
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    RESET = "\033[0m"
    BOLD = "\033[1m"


def print_header():
    print(f"{Colors.BLUE}{Colors.BOLD}")
    print("╔═══════════════════════════════════════════════════╗")
    print("║      Hardware-Diagnose - Offenes Leuchten        ║")
    print("╚═══════════════════════════════════════════════════╝")
    print(f"{Colors.RESET}\n")


def get_ram_info():
    """Gibt RAM-Informationen zurück"""
    print(f"{Colors.BLUE}[1/8] RAM-Analyse...{Colors.RESET}")
    
    try:
        result = subprocess.run(['free', '-h'], capture_output=True, text=True)
        lines = result.stdout.split('\n')
        
        # Parse die zweite Zeile (Mem:)
        mem_line = lines[1].split()
        total_ram = mem_line[1]
        used_ram = mem_line[2]
        available_ram = mem_line[6]
        
        # Konvertiere zu GB (grob)
        def parse_size(size_str):
            if 'G' in size_str:
                return float(size_str.replace('Gi', '').replace('G', ''))
            elif 'M' in size_str:
                return float(size_str.replace('Mi', '').replace('M', '')) / 1024
            return 0
        
        total_gb = parse_size(total_ram)
        available_gb = parse_size(available_ram)
        
        print(f"  Total RAM: {total_ram}")
        print(f"  Verfügbar: {available_ram}")
        print(f"  Benutzt: {used_ram}")
        
        # Bewertung
        if available_gb >= 12:
            print(f"{Colors.GREEN}✓ Ausreichend RAM für qwen2.5:14b{Colors.RESET}")
            recommendation = "qwen2.5:14b"
            status = "excellent"
        elif available_gb >= 8:
            print(f"{Colors.YELLOW}⚠ Knapp für qwen2.5:14b, besser: qwen2.5:7b{Colors.RESET}")
            recommendation = "qwen2.5:7b"
            status = "ok"
        elif available_gb >= 4:
            print(f"{Colors.YELLOW}⚠ Nur für leichte Modelle (llama3.1:8b, qwen2.5:7b){Colors.RESET}")
            recommendation = "llama3.1:8b oder qwen2.5:7b"
            status = "limited"
        else:
            print(f"{Colors.RED}✗ Zu wenig RAM für größere Modelle{Colors.RESET}")
            recommendation = "qwen2.5:1.5b (sehr leicht)"
            status = "critical"
        
        return {
            'total_gb': total_gb,
            'available_gb': available_gb,
            'recommendation': recommendation,
            'status': status
        }
    except Exception as e:
        print(f"{Colors.RED}✗ Fehler beim Auslesen: {e}{Colors.RESET}")
        return None


def get_cpu_info():
    """Gibt CPU-Informationen zurück"""
    print(f"\n{Colors.BLUE}[2/8] CPU-Analyse...{Colors.RESET}")
    
    try:
        # CPU Modell
        result = subprocess.run(['lscpu'], capture_output=True, text=True)
        lines = result.stdout.split('\n')
        
        cpu_model = None
        cpu_cores = None
        cpu_threads = None
        
        for line in lines:
            if 'Model name:' in line:
                cpu_model = line.split(':')[1].strip()
            elif line.startswith('CPU(s):'):
                cpu_threads = line.split(':')[1].strip()
            elif 'Core(s) per socket:' in line:
                cpu_cores = line.split(':')[1].strip()
        
        print(f"  Modell: {cpu_model}")
        print(f"  Kerne: {cpu_cores}")
        print(f"  Threads: {cpu_threads}")
        
        # Bewertung
        threads = int(cpu_threads) if cpu_threads else 0
        
        if threads >= 8:
            print(f"{Colors.GREEN}✓ Sehr gute CPU für LLMs{Colors.RESET}")
            status = "excellent"
        elif threads >= 4:
            print(f"{Colors.YELLOW}⚠ Ausreichende CPU, könnte aber langsam sein{Colors.RESET}")
            status = "ok"
        else:
            print(f"{Colors.RED}✗ Schwache CPU, LLMs werden sehr langsam sein{Colors.RESET}")
            status = "weak"
        
        return {
            'model': cpu_model,
            'cores': cpu_cores,
            'threads': threads,
            'status': status
        }
    except Exception as e:
        print(f"{Colors.RED}✗ Fehler: {e}{Colors.RESET}")
        return None


def get_disk_info():
    """Gibt Festplatten-Informationen zurück"""
    print(f"\n{Colors.BLUE}[3/8] Speicherplatz-Analyse...{Colors.RESET}")
    
    try:
        result = subprocess.run(['df', '-h', str(Path.home())], capture_output=True, text=True)
        lines = result.stdout.split('\n')[1]  # Zweite Zeile
        parts = lines.split()
        
        total = parts[1]
        used = parts[2]
        available = parts[3]
        percent = parts[4]
        
        print(f"  Total: {total}")
        print(f"  Benutzt: {used} ({percent})")
        print(f"  Verfügbar: {available}")
        
        # Parse verfügbarer Speicher
        def parse_size(size_str):
            if 'G' in size_str:
                return float(size_str.replace('G', ''))
            elif 'T' in size_str:
                return float(size_str.replace('T', '')) * 1024
            elif 'M' in size_str:
                return float(size_str.replace('M', '')) / 1024
            return 0
        
        available_gb = parse_size(available)
        
        if available_gb >= 50:
            print(f"{Colors.GREEN}✓ Genug Speicherplatz{Colors.RESET}")
            status = "good"
        elif available_gb >= 20:
            print(f"{Colors.YELLOW}⚠ Speicher wird knapp (Modelle brauchen ~10GB){Colors.RESET}")
            status = "tight"
        else:
            print(f"{Colors.RED}✗ Zu wenig Speicherplatz für große Modelle{Colors.RESET}")
            status = "critical"
        
        return {
            'available_gb': available_gb,
            'status': status
        }
    except Exception as e:
        print(f"{Colors.RED}✗ Fehler: {e}{Colors.RESET}")
        return None


def check_ollama_running():
    """Prüft ob Ollama läuft"""
    print(f"\n{Colors.BLUE}[4/8] Ollama-Status...{Colors.RESET}")
    
    try:
        result = subprocess.run(['pgrep', '-a', 'ollama'], capture_output=True, text=True)
        
        if result.returncode == 0:
            print(f"{Colors.GREEN}✓ Ollama läuft{Colors.RESET}")
            
            # Zeige Ressourcen-Verbrauch
            pid = result.stdout.split()[0]
            ps_result = subprocess.run(['ps', '-p', pid, '-o', '%cpu,%mem,rss'], 
                                      capture_output=True, text=True)
            if ps_result.returncode == 0:
                lines = ps_result.stdout.split('\n')
                if len(lines) > 1:
                    parts = lines[1].split()
                    cpu = parts[0]
                    mem = parts[1]
                    rss = int(parts[2]) / 1024  # KB zu MB
                    
                    print(f"  CPU: {cpu}%")
                    print(f"  RAM: {mem}% (~{rss:.0f} MB)")
            
            return True
        else:
            print(f"{Colors.YELLOW}⚠ Ollama läuft nicht{Colors.RESET}")
            print(f"  Starte mit: ollama serve")
            return False
    except Exception as e:
        print(f"{Colors.RED}✗ Fehler: {e}{Colors.RESET}")
        return False


def check_ollama_models():
    """Liste installierte Modelle"""
    print(f"\n{Colors.BLUE}[5/8] Installierte Modelle...{Colors.RESET}")
    
    try:
        result = subprocess.run(['ollama', 'list'], capture_output=True, text=True, timeout=5)
        
        if result.returncode == 0:
            lines = result.stdout.split('\n')[1:]  # Skip header
            
            models = []
            total_size = 0
            
            for line in lines:
                if line.strip():
                    parts = line.split()
                    if len(parts) >= 2:
                        name = parts[0]
                        size = parts[1]
                        models.append((name, size))
                        
                        # Parse Größe
                        if 'GB' in size:
                            total_size += float(size.replace('GB', ''))
            
            if models:
                print(f"  Gefunden: {len(models)} Modell(e)")
                for name, size in models:
                    print(f"    - {name}: {size}")
                print(f"  Gesamt: ~{total_size:.1f} GB")
            else:
                print(f"{Colors.YELLOW}⚠ Keine Modelle installiert{Colors.RESET}")
            
            return models
        else:
            print(f"{Colors.RED}✗ Ollama nicht verfügbar{Colors.RESET}")
            return []
    except Exception as e:
        print(f"{Colors.RED}✗ Fehler: {e}{Colors.RESET}")
        return []


def check_python_packages():
    """Prüfe wichtige Python-Pakete"""
    print(f"\n{Colors.BLUE}[6/8] Python-Pakete...{Colors.RESET}")
    
    packages = {
        'ollama': 'Ollama Client',
        'chromadb': 'Vektor-Datenbank',
        'sentence_transformers': 'Embeddings'
    }
    
    missing = []
    installed = []
    
    for package, description in packages.items():
        try:
            __import__(package)
            print(f"{Colors.GREEN}✓ {package}{Colors.RESET} ({description})")
            installed.append(package)
        except ImportError:
            print(f"{Colors.RED}✗ {package}{Colors.RESET} ({description}) - FEHLT!")
            missing.append(package)
    
    if missing:
        print(f"\n{Colors.YELLOW}Installiere fehlende Pakete:{Colors.RESET}")
        print(f"  pip install {' '.join(missing)}")
    
    return len(missing) == 0


def get_gpu_info():
    """Prüfe ob GPU verfügbar (optional)"""
    print(f"\n{Colors.BLUE}[7/8] GPU-Verfügbarkeit (optional)...{Colors.RESET}")
    
    try:
        # Nvidia GPU?
        result = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'],
                              capture_output=True, text=True, timeout=2)
        
        if result.returncode == 0 and result.stdout.strip():
            gpu_info = result.stdout.strip()
            print(f"{Colors.GREEN}✓ NVIDIA GPU gefunden:{Colors.RESET}")
            print(f"  {gpu_info}")
            print(f"{Colors.CYAN}  → Du könntest Ollama mit GPU beschleunigen!{Colors.RESET}")
            return True
        else:
            print(f"{Colors.YELLOW}⚠ Keine NVIDIA GPU gefunden (CPU-only){Colors.RESET}")
            return False
    except:
        print(f"{Colors.YELLOW}⚠ Keine NVIDIA GPU gefunden (CPU-only){Colors.RESET}")
        return False


def stress_test_suggestion(ram_info):
    """Gibt Stress-Test Vorschläge basierend auf RAM"""
    print(f"\n{Colors.BLUE}[8/8] Empfohlene Tests...{Colors.RESET}")
    
    if not ram_info:
        return
    
    available = ram_info['available_gb']
    
    if available >= 12:
        print(f"{Colors.GREEN}✓ Dein System sollte qwen2.5:14b problemlos schaffen{Colors.RESET}")
        print(f"\n{Colors.CYAN}Empfohlene Konfiguration:{Colors.RESET}")
        print(f"  Primär: qwen2.5:14b")
        print(f"  Fallback: qwen2.5:7b (bei langer History)")
    elif available >= 8:
        print(f"{Colors.YELLOW}⚠ Dein System ist knapp für qwen2.5:14b{Colors.RESET}")
        print(f"\n{Colors.CYAN}Empfohlene Konfiguration:{Colors.RESET}")
        print(f"  Primär: qwen2.5:7b")
        print(f"  Alternativ: llama3.1:8b")
        print(f"\n{Colors.YELLOW}WICHTIG:{Colors.RESET}")
        print(f"  - Schließe andere Programme beim Nutzen")
        print(f"  - Nutze v3.2 mit Auto-Switch")
        print(f"  - Cleane History regelmäßig mit 'clear'")
    elif available >= 4:
        print(f"{Colors.YELLOW}⚠ Dein System ist nur für leichte Modelle geeignet{Colors.RESET}")
        print(f"\n{Colors.CYAN}Empfohlene Konfiguration:{Colors.RESET}")
        print(f"  Primär: qwen2.5:7b oder llama3.1:8b")
        print(f"  Sehr leicht: qwen2.5:1.5b")
        print(f"\n{Colors.YELLOW}KRITISCH:{Colors.RESET}")
        print(f"  - qwen2.5:14b wird oft crashen!")
        print(f"  - Nutze IMMER v3.2 mit Auto-Switch")
        print(f"  - Clear History nach 5-6 Messages")
    else:
        print(f"{Colors.RED}✗ Dein System hat zu wenig RAM{Colors.RESET}")
        print(f"\n{Colors.CYAN}Mögliche Lösungen:{Colors.RESET}")
        print(f"  1. Nur sehr leichte Modelle (qwen2.5:1.5b)")
        print(f"  2. Cloud-basiert (API-Nutzung)")
        print(f"  3. Hardware-Upgrade empfohlen")


def print_summary(results):
    """Druckt Zusammenfassung"""
    print(f"\n{Colors.BOLD}{'='*60}{Colors.RESET}")
    print(f"{Colors.BOLD}ZUSAMMENFASSUNG:{Colors.RESET}\n")
    
    ram = results.get('ram')
    cpu = results.get('cpu')
    disk = results.get('disk')
    
    # Gesamtbewertung
    if ram and ram['status'] == 'excellent' and cpu and cpu['status'] in ['excellent', 'ok']:
        print(f"{Colors.GREEN}✓ AUSGEZEICHNET - Dein System ist perfekt für Ilija!{Colors.RESET}\n")
        recommendation = "Nutze qwen2.5:14b mit v3.2 (Auto-Switch als Backup)"
    elif ram and ram['status'] in ['ok', 'limited']:
        print(f"{Colors.YELLOW}⚠ GUT GENUG - Mit Einschränkungen nutzbar{Colors.RESET}\n")
        recommendation = f"Nutze {ram['recommendation']} mit v3.2 (Auto-Switch wichtig!)"
    else:
        print(f"{Colors.RED}✗ EINGESCHRÄNKT - Upgrade empfohlen{Colors.RESET}\n")
        recommendation = "Erwäge Cloud-API oder Hardware-Upgrade"
    
    print(f"{Colors.CYAN}Empfehlung:{Colors.RESET} {recommendation}")
    
    print(f"\n{Colors.BOLD}{'='*60}{Colors.RESET}\n")


def main():
    print_header()
    
    results = {}
    
    # Sammle alle Infos
    results['ram'] = get_ram_info()
    results['cpu'] = get_cpu_info()
    results['disk'] = get_disk_info()
    results['ollama_running'] = check_ollama_running()
    results['models'] = check_ollama_models()
    results['packages_ok'] = check_python_packages()
    results['gpu'] = get_gpu_info()
    
    # Stress-Test Vorschlag
    stress_test_suggestion(results['ram'])
    
    # Zusammenfassung
    print_summary(results)
    
    # Speichere Ergebnis
    report_path = Path('hardware_report.json')
    with open(report_path, 'w') as f:
        # Nur serialisierbare Daten
        serializable = {
            'ram': results['ram'],
            'cpu': results['cpu'],
            'disk': results['disk'],
            'ollama_running': results['ollama_running'],
            'packages_ok': results['packages_ok'],
            'gpu': results['gpu']
        }
        json.dump(serializable, f, indent=2)
    
    print(f"{Colors.CYAN}Report gespeichert: {report_path}{Colors.RESET}\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Abgebrochen{Colors.RESET}")
        sys.exit(1)
