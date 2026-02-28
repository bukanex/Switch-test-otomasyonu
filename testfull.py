import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk
import serial
import threading
import os
import json
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

def fpath(name):
    return BASE_DIR / name
# Harici dosyalar
from buk_command import login, send_commands
from buk_test import pingall, check_test_success

class BukTestApp:
    def __init__(self, root):
        self.root = root
        self.root.title("BUK Çoklu Cihaz Test Paneli")
        self.root.geometry("1000x850")
        
        # --- Dosya Kontrolleri ---
        self.ensure_file_exists(fpath("devices.json"), [
            {"id": 1, "name": "Cihaz", "port": "COM10", "user": "admin", "pass": "aselsan123", "baud": 115200}
        ])
        self.ensure_file_exists(fpath("test.txt"), "10.10.10.10,1\n.\n10.10.10.1,1")
        if not fpath("komutlar.json").exists():
            default_cmds = {"test1": {"commands": ["1>enable", "ping", "1>show version"]}}
            with open(fpath("komutlar.json"), "w", encoding="utf-8") as f:
                json.dump(default_cmds, f, indent=4)
        # --- Dosya Kontrolleri Bölümünün Sonu ---
        if fpath("test_backup.txt").exists():
            with open(fpath("test_backup.txt"), "r", encoding="utf-8") as backup:
                with open(fpath("test.txt"), "w", encoding="utf-8") as f:
                    f.write(backup.read())

        # --- Arayüz ---
        self.label = tk.Label(root, text="BUK Test Sistemi", font=("Arial", 16, "bold"))
        self.label.pack(pady=10)

        self.start_button = tk.Button(root, text="Testi Başlat", command=self.run_test_thread, 
                                      bg="green", fg="white", font=("Arial", 12, "bold"), padx=30, pady=10)
        self.start_button.pack(pady=10)
        
        self.target_test_name = "test1"

        # Test Seçimi Butonu
        self.select_test_btn = tk.Button(root, text="Test Seçimi", command=self.open_test_selector,
                                         bg="#8e44ad", fg="white", font=("Arial", 10, "bold"), padx=10, pady=5)
        self.select_test_btn.pack(pady=5)
        self.lbl_selected_test = tk.Label(root, text=f"Seçili Senaryo: {self.target_test_name}", font=("Arial", 10, "italic"))
        self.lbl_selected_test.pack(pady=2)

        # Buton Paneli
        self.button_frame = tk.Frame(root)
        self.button_frame.pack(pady=10)

        btn_opts = {"font": ("Arial", 10, "bold"), "padx": 10, "pady": 10, "width": 15}

        # 1. IP Listesi
        tk.Button(self.button_frame, text="Test IP Listesi", command=self.open_test_scenario_editor, 
                  bg="#575757", fg="white", **btn_opts).pack(side="left", padx=5)

        # 2. Cihaz Ayarları (YENİLENDİ)
        tk.Button(self.button_frame, text="Cihaz Yönetimi", command=self.open_device_manager, 
                  bg="#2980b9", fg="white", **btn_opts).pack(side="left", padx=5)
        
        # 3. Test Oluşturucu
        tk.Button(self.button_frame, text="Test Oluşturucu", command=self.open_macro_editor, 
                  bg="#d35400", fg="white", **btn_opts).pack(side="left", padx=5)
        
        # testfull.py -> __init__ metodunun içindeki butonlar kısmına ekle:
        tk.Button(self.button_frame, text="Port Kontrol", command=self.run_port_control_thread, 
                  bg="#16a085", fg="white", **btn_opts).pack(side="left", padx=5)

        self.log_area = scrolledtext.ScrolledText(root, width=120, height=30, state='disabled', font=("Consolas", 9))
        self.log_area.pack(pady=10, padx=10)

        self.status_label = tk.Label(root, text="Durum: Hazır", fg="blue", font=("Arial", 10))
        self.status_label.pack(pady=5)

    # --- Yardımcı Fonksiyonlar ---
    def ensure_file_exists(self, filename, content):
        if not fpath(filename).exists():
            with open(filename, "w", encoding="utf-8") as f:
                if isinstance(content, (dict, list)):
                    json.dump(content, f, indent=4)
                else:
                    f.write(content)

    def load_json(self, filename):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                return json.load(f)
        except: return []

    def save_json(self, filename, data):
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)

    def log(self, message):
        self.log_area.config(state='normal')
        self.log_area.insert(tk.END, f"[{time.strftime('%H:%M:%S')}] {message}\n")
        self.log_area.see(tk.END)
        self.log_area.config(state='disabled')

    # --- ANA TEST MANTIĞI ---
    def run_test_thread(self):
        self.start_button.config(state='disabled')
        self.log_area.config(state='normal')
        self.log_area.delete(1.0, tk.END)
        self.log_area.config(state='disabled')
        threading.Thread(target=self.main_logic, daemon=True).start()

    def main_logic(self):
        connections = {} # {device_id: serial_object}
        original_test_content = ""
        try:
            # 1. Cihazları Yükle
            devices = self.load_json(fpath("devices.json"))
            if not devices:
                self.log("❌ Kayıtlı cihaz bulunamadı! 'Cihaz Yönetimi'nden ekleyin.")
                return

            self.log(f"🔌 {len(devices)} cihaz için bağlantı başlatılıyor...")
            
            # 2. Tüm Cihazlara Bağlan ve Login Ol
            for dev in devices:
                if 1:
                    dev_id = str(dev["id"])
                    port = dev["port"]
                    name = dev["name"]
                    self.status_label.config(text=f"Bağlanıyor: {name} #{dev_id} ({port})...")
                    
                    ser = serial.Serial(
                        port=port, baudrate=dev.get("baud", 115200), 
                        bytesize=8, parity='N', stopbits=1, timeout=1
                    )
                    
                    self.log(f"Trying Login: Cihaz {dev_id}...")
                    err, msg = login(ser, dev["user"], dev["pass"])
                    
                    if err != 0:
                        self.log(f"❌ Cihaz {dev_id} Login Başarısız! ({msg}) Test İptal.")
                        ser.close()
                        return # Kritik hata, durdur
                    
                    self.log(f"✅ Cihaz {dev_id} Bağlandı ve Login Oldu.")
                    connections[dev_id] = ser
                    
                #except Exception as e:
                #    self.log(f"❌ Cihaz {dev['id']} Bağlantı Hatası: {e}")
                #    return

            self.status_label.config(text="Test Senaryosu Çalıştırılıyor...", fg="green")

            # 3. Test Senaryosunu Hazırla (Ping Blokları)
            if fpath("test.txt").exists():
                with open(fpath("test.txt"), "r", encoding="utf-8") as f:
                    original_test_content = f.read()
                ping_scenarios = [s.strip() for s in original_test_content.replace("\r\n", "\n").split("\n.\n") if s.strip()]
            else:
                ping_scenarios = []
            
            ping_counter = 0

            # 4. Komutları Yürüt
            all_commands_db = self.load_json(fpath("komutlar.json"))
            if self.target_test_name not in all_commands_db:
                self.log(f"❌ '{self.target_test_name}' senaryosu bulunamadı!")
                return
            
            commands = all_commands_db[self.target_test_name].get("commands", [])
            
            for cmd_line in commands:
                cmd_line = cmd_line.strip()
                if not cmd_line: continue

                # --- PING KOMUTU ---
                if cmd_line.lower() == "ping":
                    self.log(f"\n⏳ --- PING TESTİ ({ping_counter+1}) ---")
                    
                    # Ping bloğunu ayarla
                    current_block = ping_scenarios[ping_counter] if ping_counter < len(ping_scenarios) else (ping_scenarios[-1] if ping_scenarios else "")
                    with open(fpath("test.txt"), "w", encoding="utf-8") as f:
                        f.write(current_block)
                    
                    # Ping at
                    results = pingall(self)
                    if check_test_success(results):
                        self.log("✅ Ping Testi BAŞARILI")
                    else:
                        self.log("❌ Ping Testi BAŞARISIZ - Test Durduruluyor")
                        break # Ping başarısızsa dur
                    
                    ping_counter += 1

                # --- CİHAZ KOMUTU (Format: "1>enable" veya "ALL>write") ---
                elif ">" in cmd_line:
                    target, command = cmd_line.split(">", 1)
                    target = target.upper().strip()
                    command = command.strip()

                    targets_to_send = []
                    if target == "ALL":
                        targets_to_send = list(connections.values())
                        log_prefix = "TÜM CİHAZLAR"
                    elif target in connections:
                        targets_to_send = [connections[target]]
                        log_prefix = f"Cihaz {target}"
                    else:
                        self.log(f"⚠️ Bilinmeyen Hedef Cihaz: {target} (Komut atlandı)")
                        continue

                    self.log(f"📡 [{log_prefix}] Komut: {command}")
                    for ser_conn in targets_to_send:
                        err, read = send_commands(ser_conn, [command])
                        if err != 0:
                            self.log(f"❌ Hata Aldı: {read}")
                
                else:
                    self.log(f"⚠️ Format Hatası (Hedef Belirtilmemiş): {cmd_line}")

            self.log("\n✅✅ TEST TAMAMLANDI ✅✅")
            self.status_label.config(text="Test Tamamlandı", fg="green")

        except Exception as e:
            self.log(f"❌ GENEL HATA: {e}")
            import traceback
            traceback.print_exc()

        finally:
            # Bağlantıları Kapat
            for ser in connections.values():
                if ser.is_open: ser.close()
            
            # Test biterken (başarılı veya hatayla) orijinal içeriği geri yükle
            if original_test_content:
                with open(fpath("test.txt"), "w", encoding="utf-8") as f:
                    f.write(original_test_content)
            
            self.start_button.config(state='normal')

    # testfull.py -> BukTestApp class'ının içine ekle:
    def port_control_logic(self):
        devices = self.load_json(fpath("devices.json"))
        if not devices:
            self.log("❌ Kayıtlı cihaz bulunamadı!")
            return

        self.log("🔍 Tüm cihazlar için Port Kontrolü başlatılıyor...\n")
        
        for dev in devices:
            dev_id = str(dev["id"])
            port = dev["port"]
            name = dev["name"]
            
            self.log(f"📡 {name} (#{dev_id}) - {port} bağlanıyor...")
            
            try:
                ser = serial.Serial(
                    port=port, baudrate=dev.get("baud", 115200), 
                    bytesize=8, parity='N', stopbits=1, timeout=1
                )
                
                # Login Ol
                err, msg = login(ser, dev["user"], dev["pass"])
                
                if err == 0:
                    self.log(f"✅ {name} Login Başarılı. Veriler çekiliyor...")
                    
                    time.sleep(0.5)
                    ser.read_all() # Buffer'ı temizle
                    
                    # 2. Komutu gönder
                    ser.write(b"show ip interface brief\r")
                    
                    # 3. Verinin TAMAMINI bekle (Prompt gelene kadar oku)
                    full_output = ""
                    timeout_limit = 15 # Max 15 saniye bekle
                    start_time = time.time()
                    
                    while time.time() - start_time < timeout_limit:
                        if ser.in_waiting > 0:
                            chunk = ser.read(ser.in_waiting).decode(errors="ignore")
                            full_output += chunk
                            # Eğer çıktıda prompt ( # veya > ) belirdiyse işlem bitmiştir
                            if "#" in chunk or ">" in chunk:
                                break
                        time.sleep(0.2)
                    if "-- more --" in full_output:
                        ser.write(b"a")
                        start_time = time.time()
                        while time.time() - start_time < timeout_limit:
                            if ser.in_waiting > 0:
                                chunk = ser.read(ser.in_waiting).decode(errors="ignore")
                                full_output += chunk
                                # Eğer çıktıda prompt ( # veya > ) belirdiyse işlem bitmiştir
                                if "#" in chunk or ">" in chunk:
                                    break
                            time.sleep(0.2)

                    # Ekranda temiz çıktı göstermek için
                    self.log(f"\n--- {name} ÇIKTISI ---\n{full_output.strip()}\n" + "-"*40)
                else:
                    self.log(f"❌ Login Başarısız ({name}): {msg}")
                
                ser.close()
                
            except Exception as e:
                self.log(f"❌ Bağlantı Hatası ({name}): {e}")

        self.log("\n✅ TÜM PORT KONTROLLERİ TAMAMLANDI ✅")
        self.status_label.config(text="Port Kontrolü Bitti", fg="green")
    # --- CİHAZ YÖNETİMİ GUI ---
    def open_device_manager(self):
        win = tk.Toplevel(self.root)
        win.title("Cihaz Yönetimi")
        win.geometry("500x400")

        win.transient(self.root)
        win.grab_set()

        # Sol taraf: Liste
        frame_list = tk.Frame(win)
        frame_list.pack(side="left", fill="y", padx=10, pady=10)
        
        lbl_list = tk.Label(frame_list, text="Kayıtlı Cihazlar")
        lbl_list.pack()
        
        listbox = tk.Listbox(frame_list, width=20, height=15)
        listbox.pack(pady=5)

        # Sağ taraf: Form
        frame_form = tk.Frame(win)
        frame_form.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        entries = {}
        fields = ["İsim","ID (Sayı)", "Port (COMx)", "Baudrate", "User", "Pass"]
        keys = ["name","id", "port", "baud", "user", "pass"]

        for i, field in enumerate(fields):
            tk.Label(frame_form, text=field + ":").grid(row=i, column=0, sticky="e", pady=5)
            ent = tk.Entry(frame_form)
            ent.grid(row=i, column=1, pady=5)
            entries[keys[i]] = ent

        devices = self.load_json(fpath("devices.json"))

        def refresh_list():
            listbox.delete(0, tk.END)
            for d in devices:
                listbox.insert(tk.END, f"{d['name']} #{d['id']} ({d['port']})")

        def on_select(event):
            idx = listbox.curselection()
            if not idx: return
            dev = devices[idx[0]]
            for k in keys:
                entries[k].delete(0, tk.END)
                entries[k].insert(0, str(dev.get(k, "")))

        listbox.bind('<<ListboxSelect>>', on_select)

        def save_device():
            try:
                new_dev = {
                    "name": entries["name"].get(),
                    "id": int(entries["id"].get()),
                    "port": entries["port"].get(),
                    "baud": int(entries["baud"].get()),
                    "user": entries["user"].get(),
                    "pass": entries["pass"].get()
                }
                
                # Varsa güncelle, yoksa ekle
                found = False
                for i, d in enumerate(devices):
                    if d["id"] == new_dev["id"]:
                        devices[i] = new_dev
                        found = True
                        break
                if not found:
                    devices.append(new_dev)
                
                self.save_json(fpath("devices.json"), devices)
                refresh_list()
                messagebox.showinfo("Başarılı", "Cihaz Kaydedildi.")
            except Exception as e:
                messagebox.showerror("Hata", f"Girdi hatası: {e}")

        def delete_device():
            idx = listbox.curselection()
            if not idx: return
            del devices[idx[0]]
            self.save_json(fpath("devices.json"), devices)
            refresh_list()

        tk.Button(frame_form, text="Kaydet / Güncelle", command=save_device, bg="green", fg="white").grid(row=6, column=0, columnspan=2, pady=10, sticky="ew")
        tk.Button(frame_form, text="Seçiliyi Sil", command=delete_device, bg="red", fg="white").grid(row=7, column=0, columnspan=2, sticky="ew")

        refresh_list()

    # --- TEST OLUŞTURUCU GUI (Macro Editor) ---
    def open_macro_editor(self):
        win = tk.Toplevel(self.root)
        win.title("Test Senaryosu Oluşturucu")
        win.geometry("600x600")

        win.transient(self.root)
        win.grab_set()

        # Test Adı
        tk.Label(win, text="Test Adı (Örn: test1):").pack(pady=5)
        entry_name = tk.Entry(win)
        entry_name.pack()
        
        # Cihaz Seçici
        tk.Label(win, text="Komut Hangi Cihaza Gitsin?").pack(pady=(10,0))
        
        dev_frame = tk.Frame(win)
        dev_frame.pack()
        
        devices = self.load_json(fpath("devices.json"))
        dev_ids = [str(d["id"]) for d in devices]
        
        target_var = tk.StringVar(value="1")
        cmb_target = ttk.Combobox(dev_frame, textvariable=target_var, values=["ALL"] + dev_ids, state="readonly", width=10)
        cmb_target.pack(side="left", padx=5)
        
        cmd_entry = tk.Entry(dev_frame, width=30)
        cmd_entry.pack(side="left", padx=5)
        
        text_cmds = tk.Text(win, height=20, width=60, font=("Consolas", 10))
        text_cmds.pack(pady=10)

        def add_cmd():
            t = target_var.get()
            c = cmd_entry.get().strip()
            if c:
                text_cmds.insert(tk.END, f"{t}>{c}\n")
                cmd_entry.delete(0, tk.END)

        def add_ping():
            text_cmds.insert(tk.END, "ping\n")

        btn_add = tk.Button(dev_frame, text="Komut Ekle", command=add_cmd, bg="#3498db", fg="white")
        btn_add.pack(side="left")
        
        tk.Button(win, text="PING ADIMI EKLE", command=add_ping, bg="orange", fg="white").pack(pady=2)

        # Yükleme ve Kaydetme
        all_cmds = self.load_json(fpath("komutlar.json"))

        def load_test():
            name = entry_name.get()
            if name in all_cmds:
                text_cmds.delete("1.0", tk.END)
                text_cmds.insert("1.0", "\n".join(all_cmds[name]["commands"]))
            else:
                messagebox.showwarning("Uyarı", "Bu isimde test yok.")

        def save_test():
            name = entry_name.get().strip()
            if not name: return
            lines = [l.strip() for l in text_cmds.get("1.0", tk.END).strip().split("\n") if l.strip()]
            all_cmds[name] = {"commands": lines}
            self.save_json(fpath("komutlar.json"), all_cmds)
            messagebox.showinfo("Başarılı", "Test kaydedildi!")

        tk.Button(win, text="Mevcut Testi Yükle", command=load_test).pack(pady=5)
        tk.Button(win, text="SENARYOYU KAYDET", command=save_test, bg="green", fg="white", width=20, pady=5).pack(pady=10)

    # --- Test IP Editörü ---
    def open_test_scenario_editor(self):
        win = tk.Toplevel(self.root)
        win.title("Ping Listesi Düzenle")
        win.geometry("400x500")
        
        win.transient(self.root)
        win.grab_set()

        tk.Label(win, text="Ping Blokları (Araya sadece '.' koyun)").pack()
        txt = tk.Text(win, font=("Consolas", 10))
        txt.pack(fill="both", expand=True)
        
        if fpath("test.txt").exists():
            with open(fpath("test.txt"), "r") as f: txt.insert("1.0", f.read())
            
        def save():
            content = txt.get("1.0", tk.END).strip()
            # Hem ana dosyayı hem yedeği güncelle
            with open(fpath("test.txt"), "w", encoding="utf-8") as f: f.write(content)
            with open(fpath("test_backup.txt"), "w", encoding="utf-8") as f: f.write(content)
            win.destroy()
            
        tk.Button(win, text="KAYDET", command=save, bg="green", fg="white").pack(pady=5)

    def open_test_selector(self):
        win = tk.Toplevel(self.root)
        win.geometry("300x150")

        win.transient(self.root)
        win.grab_set()

        tk.Label(win, text="Test Adı:").pack(pady=10)
        e = tk.Entry(win)
        e.insert(0, self.target_test_name)
        e.pack()
        def set_t():
            self.target_test_name = e.get()
            self.lbl_selected_test.config(text=f"Seçili: {self.target_test_name}")
            win.destroy()
        tk.Button(win, text="Seç", command=set_t).pack(pady=10)

    def run_port_control_thread(self):
        self.log_area.config(state='normal')
        self.log_area.delete(1.0, tk.END)
        self.log_area.config(state='disabled')
        threading.Thread(target=self.port_control_logic, daemon=True).start()

if __name__ == "__main__":
    root = tk.Tk()
    app = BukTestApp(root)
    root.mainloop()