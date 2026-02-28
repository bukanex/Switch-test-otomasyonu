import subprocess
import platform
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

def fpath(name):
    return BASE_DIR / name
def ping(ip, count=3, timeout=2):
    system = platform.system().lower()

    if system == "windows":
        cmd = ["ping", "-n", str(count), "-w", str(timeout * 1000), ip]
    else:
        cmd = ["ping", "-c", str(count), "-W", str(timeout), ip]

    # Komut satırı penceresini gizlemek için (Windows)
    startupinfo = None
    if system == "windows":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            startupinfo=startupinfo
        )
        return result.returncode == 0
    except Exception as e:
        print(f"Ping hatasi: {e}")
        return False

def get_test_config():
    """test.txt dosyasından IP ve beklenen sonuçları okur."""
    config_file = fpath("test.txt")
    tests = []
    
    if not os.path.exists(config_file):
        # Dosya yoksa varsayılanları oluştur
        with open(config_file, "w") as f:
            f.write("10.10.10.10,1\n10.10.10.1,1\n10.10.10.5,1")
        tests = [("10.10.10.10", 1), ("10.10.10.1", 1), ("10.10.10.5", 1)]
    else:
        with open(config_file, "r") as f:
            lines = f.readlines()
            for line in lines:
                parts = line.strip().split(",")
                if len(parts) >= 1:
                    ip = parts[0].strip()
                    expected = int(parts[1].strip()) if len(parts) > 1 else 1
                    tests.append((ip, expected))
    return tests

def pingall(self):
    """
    test.txt dosyasındaki tüm IP'leri pingler.
    Dönüş: [Gerçekleşen Sonuçlar Listesi] (Örn: [1, 0, 1])
    """
    tests = get_test_config()
    results = []
    
    print(f"--- Ping Testi Başlıyor ({len(tests)} Adres) ---")
    
    for ip, expected in tests:
        success = ping(ip)
        status = 1 if success else 0
        
        if status == expected:
            print(f"⏳ {ip} -> Sonuç: {status} (Beklenen: {expected}) [OK]")
            self.log(f"⏳ {ip} -> Sonuç: {status} (Beklenen: {expected}) [OK]")
        else:
            print(f"⏳ {ip} -> Sonuç: {status} (Beklenen: {expected}) [HATA]")
            self.log(f"⏳ {ip} -> Sonuç: {status} (Beklenen: {expected}) [HATA]")
            
        results.append(status)
        
    return results

def check_test_success(current_results):
    tests = get_test_config()
    expected_results = [t[1] for t in tests]
    return current_results == expected_results