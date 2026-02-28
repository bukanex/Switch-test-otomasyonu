import serial
import time
import json
import os

# --- LOGIN VE KOMUT GÖNDERME ---
def send_commands(ser, commands, delay=3, echo=1):
    for cmd in commands:
        ser.write((f"{cmd}\r").encode())
        print(f"sent data: {cmd}\r")
        time.sleep(1)
        starttime = time.time()
        while 1:
            time.sleep(0.5)
            read=ser.read_all().decode(errors="ignore")
            endtime = time.time()
            if read.strip()!="":
                if echo:print(read)
                #if echo:print("broke")
                break
            if endtime - starttime > 15: 
                print("no response")
                return 405,"HATA: no response"
    return 0,read.strip()

def login(ser, consolelogin, consolepass, input="",tries=5):
    
    er,read = send_commands(ser,[input])
    if "(" in read :
        if "Version" in read:
            1
        else:
            return login(ser,consolelogin,consolepass,"exit")
    if "Syntax error" in read:
        return 406,"HATA: Invalid Syntax"
    if "locked" in read:
        return 409,"Hesap kilitli"
    if "more" in read:
        return login(ser,consolelogin,consolepass,"a")
    if "incorrect" in read:
        return 422,"Şifre hatası"
    if "#" in read:
        print("Login başarılı")
        return 0,1
    if ">" in read:
        return login(ser,consolelogin,consolepass,"enable")
    if "login:" in read:
        return login(ser,consolelogin,consolepass,consolelogin)
    if "Password:" in read:
        return login(ser,consolelogin,consolepass,consolepass)
    
    time.sleep(2)
    print(f"Cevap yok. Son {tries} deneme")
    if tries:
        return login(ser,consolelogin,consolepass,"",tries-1)
    
    if er:return er,read
    return 1,"Bağlantı hatası"