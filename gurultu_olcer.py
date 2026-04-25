import tkinter as tk
from tkinter import ttk, messagebox
import pyaudio
import numpy as np
import threading
import time
from datetime import datetime

class AkilliSinifPaneli:
    def __init__(self, root):
        self.root = root
        self.root.title("Pro Sınıf Yönetim Paneli v2.0")
        self.root.geometry("600x750")
        self.root.configure(bg="#1a1a2e")

        # Değişkenler
        self.esik_degeri = tk.IntVar(value=1000)
        self.ihlal_sayaci = 0
        self.kayit_modu = tk.BooleanVar(value=True)
        self.ses_verileri = [0] * 50 # Grafik için son 50 veri
        
        self.arayuz_hazirla()
        
        # Ses Ayarları
        self.p = pyaudio.PyAudio()
        self.stream = self.p.open(format=pyaudio.paInt16, channels=1, rate=44100,
                                  input=True, frames_per_buffer=1024)

        threading.Thread(target=self.dinleme_dongusu, daemon=True).start()

    def arayuz_hazirla(self):
        # Üst Panel - Mod Seçimi
        mod_frame = tk.Frame(self.root, bg="#16213e", pady=10)
        mod_frame.pack(fill="x")
        
        tk.Label(mod_frame, text="Çalışma Modu:", fg="white", bg="#16213e").pack(side="left", padx=10)
        self.mod_secici = ttk.Combobox(mod_frame, values=["Sınav (Sessiz)", "Ders (Normal)", "Grup Çalışması", "Serbest"])
        self.mod_secici.current(1)
        self.mod_secici.pack(side="left", padx=5)
        self.mod_secici.bind("<<ComboboxSelected>>", self.mod_ayarla)

        # Grafik Alanı
        self.grafik_canvas = tk.Canvas(self.root, width=500, height=100, bg="#0f3460", highlightthickness=0)
        self.grafik_canvas.pack(pady=20)

        # Trafik Lambası
        self.lamba_canvas = tk.Canvas(self.root, width=120, height=320, bg="#1a1a2e", highlightthickness=0)
        self.lamba_canvas.pack()
        self.kirmizi = self.lamba_canvas.create_oval(10, 10, 110, 110, fill="#330000")
        self.sari = self.lamba_canvas.create_oval(10, 115, 110, 215, fill="#333300")
        self.yesil = self.lamba_canvas.create_oval(10, 220, 110, 320, fill="#003300")

        # İstatistikler
        self.lbl_durum = tk.Label(self.root, text="DURUM: SAKİN", font=("Arial", 16, "bold"), bg="#1a1a2e", fg="#4ecca3")
        self.lbl_durum.pack(pady=10)
        
        self.lbl_ihlal = tk.Label(self.root, text="Toplam İhlal Süresi: 0.0s", fg="white", bg="#1a1a2e")
        self.lbl_ihlal.pack()

        # Hassasiyet Slider
        tk.Label(self.root, text="Manuel Hassasiyet Ayarı", fg="#95a5a6", bg="#1a1a2e").pack(pady=(20,0))
        self.slider = ttk.Scale(self.root, from_=100, to=4000, variable=self.esik_degeri, orient="horizontal", length=400)
        self.slider.pack(pady=10)

    def mod_ayarla(self, event):
        mod = self.mod_secici.get()
        if "Sınav" in mod: self.esik_degeri.set(400)
        elif "Ders" in mod: self.esik_degeri.set(1000)
        elif "Grup" in mod: self.esik_degeri.set(2200)
        else: self.esik_degeri.set(4000)

    def grafik_ciz(self, yeni_rms):
        self.ses_verileri.pop(0)
        self.ses_verileri.append(yeni_rms)
        self.grafik_canvas.delete("line")
        
        points = []
        for i, v in enumerate(self.ses_verileri):
            x = i * 10
            y = 100 - (min(v, 4000) / 40)
            points.extend([x, y])
        
        self.grafik_canvas.create_line(points, fill="#e94560", tags="line", width=2)

    def log_yaz(self, mesaj):
        with open("sinif_loglari.txt", "a", encoding="utf-8") as f:
            zaman = datetime.now().strftime("%H:%M:%S")
            f.write(f"[{zaman}] {mesaj}\n")

    def dinleme_dongusu(self):
        kirmizi_baslangic = None
        while True:
            try:
                data = np.frombuffer(self.stream.read(1024, exception_on_overflow=False), dtype=np.int16)
                rms = np.sqrt(np.mean(data**2))
                
                self.root.after(0, self.grafik_ciz, rms)
                esik = self.esik_degeri.get()

                # Işık Mantığı
                if rms > esik:
                    self.root.after(0, lambda: self.isik_yak("red"))
                    if kirmizi_baslangic is None: kirmizi_baslangic = time.time()
                    sure = time.time() - kirmizi_baslangic
                    self.ihlal_sayaci += 0.1
                    self.root.after(0, lambda s=sure: self.lbl_ihlal.config(text=f"Toplam İhlal Süresi: {int(self.ihlal_sayaci)}s"))
                    
                    if sure > 5: # 5 saniyeden fazla gürültü
                        self.log_yaz("Kritik Gürültü Seviyesi Aşıldı!")
                        kirmizi_baslangic = time.time() # Resetle ki sürekli log atmasın
                
                elif rms > esik * 0.6:
                    self.root.after(0, lambda: self.isik_yak("yellow"))
                    kirmizi_baslangic = None
                else:
                    self.root.after(0, lambda: self.isik_yak("green"))
                    kirmizi_baslangic = None
                
                time.sleep(0.1)
            except: break

    def isik_yak(self, renk):
        self.lamba_canvas.itemconfig(self.kirmizi, fill="#330000")
        self.lamba_canvas.itemconfig(self.sari, fill="#333300")
        self.lamba_canvas.itemconfig(self.yesil, fill="#003300")
        
        if renk == "red":
            self.lamba_canvas.itemconfig(self.kirmizi, fill="#ff0000")
            self.lbl_durum.config(text="DURUM: ÇOK GÜRÜLTÜLÜ!", fg="#e94560")
        elif renk == "yellow":
            self.lamba_canvas.itemconfig(self.sari, fill="#ffff00")
            self.lbl_durum.config(text="DURUM: SES ARTIYOR", fg="#f1c40f")
        else:
            self.lamba_canvas.itemconfig(self.yesil, fill="#00ff00")
            self.lbl_durum.config(text="DURUM: SAKİN / İDEAL", fg="#4ecca3")

if __name__ == "__main__":
    root = tk.Tk()
    app = AkilliSinifPaneli(root)
    root.mainloop()