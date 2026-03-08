import cv2
import mediapipe as mp
import time
import pyautogui
from collections import deque
import numpy as np

# MediaPipe El Modelini Yükleme
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=True,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.5
)
mp_draw = mp.solutions.drawing_utils

# Kamera Başlatma
cap = cv2.VideoCapture(0)

# Parmak indeksleri
TIPS = [4, 8, 12, 16, 20]  # Parmak uçları
PIPS = [2, 6, 10, 14, 18]  # Orta eklemler

# FPS 
previous_time = 0
current_time = 0
fps = 0

# Ortalama fps buffer
fps_buffer = deque(maxlen=30)  # Son 30 kareyi sakla

# Delay kontrolü için değişkenler
last_gesture_time = 0
gesture_show_duration = 1.0
gesture_cooldown = 3.0  # 3 saniye delay
is_showing_gesture = False
current_gesture = None
is_in_cooldown = False

# Youtube kontrol değişkenleri
last_youtube_action_time = 0
youtube_action_cooldown = 2.0  # 2 saniye delay

# Global değişkenler
landmarks = []
hand_landmarks = None

# YouTube üzerinde gösterilecek jest bilgisi için
current_gesture_emoji = ""
current_gesture_text = ""

print("=" * 60)
print("🎬 YOUTUBE EL KONTROL SİSTEMİ")
print("=" * 60)
print("👍 PLAY: Başparmak yukarı, diğerleri kapalı")
print("✋ PAUSE: Tüm parmaklar açık")
print("☝️ VOLUME UP: Sadece işaret parmağı açık")
print("👇 VOLUME DOWN: İşaret açık, diğer parmak kapalı")
print("👆 FULL SCREEN: L-Gesture (işaret yukarı + başparmak yan)")
print("✌️ HALF SCREEN: Victory işareti (işaret+orta)")
print("👉 NEXT VIDEO: 2 parmak açık (işaret + orta)")
print("👎 PREVIOUS VIDEO: Başparmak SOLA doğru (Diğerleri kapalı)")
print("=" * 60)
print("⚠️  YouTube penceresini AKTİF yapın (üzerine tıklayın)")
print("❌ Çıkış için 'q' tuşuna basın")
print("=" * 60)

# PyAutoGUI ayarları
pyautogui.FAILSAFE = False  # Köşeye gidince durmasın
pyautogui.PAUSE = 0.1  # Her komut arası 0.1 saniye bekle


# YouTube üzerinde küçük jest göstergesi çizmek için fonksiyon
def create_gesture_overlay(gesture_emoji, gesture_name):
    """YouTube üzerinde gösterilecek küçük overlay oluştur"""
    overlay = np.zeros((100, 200, 4), dtype=np.uint8)
    # Arka plan (yarı şeffaf siyah)
    cv2.rectangle(overlay, (0, 0), (200, 100), (0, 0, 0, 200), -1)
    # Kenar çizgisi
    cv2.rectangle(overlay, (0, 0), (199, 99), (255, 255, 255, 255), 1)
    # Emoji
    cv2.putText(overlay, gesture_emoji, (70, 45), 
                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255, 255), 3)
    # Jest adı
    cv2.putText(overlay, gesture_name, (10, 80), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200, 255), 1)
    return overlay

def show_youtube_overlay():
    """YouTube üzerinde jest göstergesini göster (Terminal çıktısı)"""
    if not current_gesture_emoji or not current_gesture_text:
        return
    try:
        print(f"🎮 {current_gesture_emoji} {current_gesture_text}")
    except Exception as e:
        print(f"Overlay hatası: {e}")

# --- PARMAK DURUM KONTROL FONKSİYONLARI ---

def check_finger_states_horizontal():
    """Sağa bakan parmakları kontrol eder (Pozitif X)"""
    finger_states = []
    # Yatay baş parmağı (SAĞA)
    if landmarks[4][0] > landmarks[2][0] + 5 and landmarks[4][1] < landmarks[2][1] + 15:
        finger_states.append(True)
    else:
        finger_states.append(False)

    for i in range(1, 5):
        tip_idx = TIPS[i]
        pip_idx = PIPS[i]
        if landmarks[tip_idx][1] < landmarks[pip_idx][1] - 10:
            finger_states.append(True)
        else:
            finger_states.append(False)
    return finger_states
            
def check_finger_states_horizontal_and_negative():
    """Sola bakan parmakları kontrol eder (Negatif X)"""
    finger_states = []
    # Yatay baş parmağı (SOLA)
    # Başparmak ucu, orta eklemden daha solda mı?
    if landmarks[4][0] < landmarks[2][0] - 5: 
        finger_states.append(True)
    else:
        finger_states.append(False)

    for i in range(1, 5):
        tip_idx = TIPS[i]
        pip_idx = PIPS[i]
        if landmarks[tip_idx][1] < landmarks[pip_idx][1] - 10:
            finger_states.append(True)
        else:
            finger_states.append(False)
    return finger_states

def check_finger_states_vertical():
    """Yukarı bakan parmakları kontrol eder"""
    finger_states = []
    # Dikey baş parmağı
    if landmarks[4][1] < landmarks[2][1] - 15 and landmarks[4][0] > landmarks[2][0] - 5:
        finger_states.append(True)
    else:
        finger_states.append(False)
                    
    for i in range(1, 5):
        tip_idx = TIPS[i]
        pip_idx = PIPS[i]
        if landmarks[tip_idx][0] > landmarks[pip_idx][0] - 10:
            finger_states.append(True)
        else:
            finger_states.append(False)
    return finger_states

def check_finger_states_vertical_and_negative():
    finger_states = []
    # Dikey baş parmağı (Ters durumlar için)
    if landmarks[4][1] > landmarks[2][1] - 15 and landmarks[4][0] > landmarks[2][0] - 5:
        finger_states.append(True)
    else:
        finger_states.append(False)
                    
    for i in range(1, 5):
        tip_idx = TIPS[i]
        pip_idx = PIPS[i]
        if landmarks[tip_idx][0] > landmarks[pip_idx][0] - 10:
            finger_states.append(True)
        else:
            finger_states.append(False)
    return finger_states


# Youtube kontrol fonksiyonu
def control_youtube(gesture):
    global last_youtube_action_time, current_time, current_gesture_emoji, current_gesture_text
    
    if current_time - last_youtube_action_time < youtube_action_cooldown:
        return
    
    gesture_map = {
        "PLAY": ("👍", "PLAY"),
        "PAUSE": ("✋", "PAUSE"),
        "VOLUME UP": ("☝️", "VOLUME UP"),
        "VOLUME DOWN": ("👇", "VOLUME DOWN"),
        "FULL SCREEN": ("👆", "FULL SCREEN"),
        "HALF SCREEN": ("✌️", "HALF SCREEN"),
        "NEXT VIDEO": ("👉", "NEXT"),
        "PREVIOUS VIDEO": ("👎", "PREVIOUS") # Emoji sola bakan parmak temsili
    }
    
    if gesture in gesture_map:
        current_gesture_emoji, current_gesture_text = gesture_map[gesture]
    
    show_youtube_overlay()
    
    try:
        if gesture == "PLAY":
            pyautogui.press('space')
            print("▶️ PLAY")
        elif gesture == "PAUSE":
            pyautogui.press('k')
            print("⏸️ PAUSE")
        elif gesture == "VOLUME UP":
            pyautogui.press('up')
            print("🔊 VOLUME UP")
        elif gesture == "VOLUME DOWN":
            pyautogui.press('down')
            print("🔉 VOLUME DOWN")
        elif gesture == "FULL SCREEN":
            pyautogui.press('f')
            print("🖥️ FULL SCREEN")
        elif gesture == "HALF SCREEN":
            pyautogui.press('escape')
            print("📺 HALF SCREEN")
        elif gesture == "NEXT VIDEO":
            pyautogui.press('N')
            print("⏭️ NEXT VIDEO")
        elif gesture == "PREVIOUS VIDEO":
            pyautogui.press('P') # Youtube'da önceki video kısayolu P'dir
            print("⏮️ PREVIOUS VIDEO")

        last_youtube_action_time = current_time
        
    except Exception as e:
        print(f"YouTube kontrol hatası: {e}")


while True:
    success, img = cap.read()
    if not success:
        continue
    
    img = cv2.flip(img, 1) # Ayna efekti
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    
    # FPS hesaplama
    current_time = time.time()
    if previous_time > 0:
        frame_time = current_time - previous_time
        if frame_time > 0:
            current_fps = 1.0 / frame_time
            fps_buffer.append(current_fps)
            if len(fps_buffer) > 0:
                fps = sum(fps_buffer) / len(fps_buffer)
    previous_time = current_time

    # El tespiti
    results = hands.process(img_rgb)
    
    gesture_text = "👆 Elinizi gösterin"
    gesture_color = (100, 200, 255)
    gesture_emoji = ""
    
    # Zaman ve Cooldown Kontrolü
    if last_gesture_time > 0:
        time_since_last_gesture = current_time - last_gesture_time
        
        if is_showing_gesture:
            # Jest gösterim süresi
            if time_since_last_gesture >= gesture_show_duration:
                is_showing_gesture = False
                is_in_cooldown = True
                last_gesture_time = current_time
                current_gesture_emoji = ""
                current_gesture_text = ""
            else:
                gesture_text = f"{gesture_emoji} {current_gesture}"
                gesture_color = current_gesture_color

                if results.multi_hand_landmarks:
                    for hl in results.multi_hand_landmarks:
                        mp_draw.draw_landmarks(img, hl, mp_hands.HAND_CONNECTIONS)

                # Vurgulamalar (Mevcut jesti ekranda tutma)
                # ... (Bu kısım aşağıdaki if bloklarında detaylı yapıldığı için özet geçildi)
                
        elif is_in_cooldown:
            # Bekleme süresi
            if time_since_last_gesture >= gesture_cooldown:
                is_in_cooldown = False
                gesture_text = "👆 Yeni jest için hazır"
                gesture_color = (255, 255, 100)
            else:
                remaining_time = gesture_cooldown - time_since_last_gesture
                gesture_text = f"⏳ Bekle: {remaining_time:.1f}s"
                gesture_color = (100, 200, 255)

    # Yeni jest algılama
    if not is_showing_gesture and not is_in_cooldown and results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            
            h, w, c = img.shape
            landmarks = []
            for lm in hand_landmarks.landmark:
                landmarks.append([int(lm.x * w), int(lm.y * h)])
        
            # Tüm durumları kontrol et
            finger_states_horizontal = check_finger_states_horizontal()
            finger_states_vertical = check_finger_states_vertical()
            # Sola bakan parmaklar için kontrol (Previous Video için)
            finger_states_horizontal_and_negative = check_finger_states_horizontal_and_negative() 
            
            
            # --- JEST TANIMLAMALARI ---

            # PLAY: 👍 Başparmak yukarı, diğerleri kapalı
            if (finger_states_vertical[0] == True and 
                finger_states_horizontal[1] == False and 
                finger_states_horizontal[2] == False and 
                finger_states_horizontal[3] == False and 
                finger_states_horizontal[4] == False):
                
                current_gesture = "PLAY"
                gesture_emoji = "👍"
                current_gesture_color = (0, 255, 0)
                control_youtube("PLAY")
                
                if len(landmarks) > 4:
                    cv2.circle(img, (landmarks[4][0], landmarks[4][1]), 15, (0, 255, 0), -1)
                
                last_gesture_time = current_time
                is_showing_gesture = True
                gesture_text = f"{gesture_emoji} {current_gesture}"
                gesture_color = current_gesture_color
                continue

            # PAUSE: ✋ Tüm parmaklar açık
            elif (finger_states_horizontal[0] == True and 
                  finger_states_horizontal[1] == True and 
                  finger_states_horizontal[2] == True and 
                  finger_states_horizontal[3] == True and 
                  finger_states_horizontal[4] == True):
                
                current_gesture = "PAUSE"
                gesture_emoji = "✋"
                current_gesture_color = (0, 0, 255)
                control_youtube("PAUSE")

                for tip_idx in TIPS:
                    if tip_idx < len(landmarks):
                        cv2.circle(img, (landmarks[tip_idx][0], landmarks[tip_idx][1]), 10, (0, 0, 255), -1)

                last_gesture_time = current_time
                is_showing_gesture = True
                gesture_text = f"{gesture_emoji} {current_gesture}"
                gesture_color = current_gesture_color
                continue

            # VOLUME UP: ☝️ Sadece işaret parmağı açık
            elif (finger_states_horizontal[0] == False and 
                  finger_states_horizontal[1] == True and 
                  finger_states_horizontal[2] == False and 
                  finger_states_horizontal[3] == False and 
                  finger_states_horizontal[4] == False):
                
                current_gesture = "VOLUME UP"
                gesture_emoji = "☝️"
                current_gesture_color = (255, 255, 0)
                control_youtube("VOLUME UP")

                if len(landmarks) > 8:
                    cv2.circle(img, (landmarks[8][0], landmarks[8][1]), 15, (255, 255, 0), -1)
                
                last_gesture_time = current_time
                is_showing_gesture = True
                gesture_text = f"{gesture_emoji} {current_gesture}"
                gesture_color = current_gesture_color
                continue

            # VOLUME DOWN: 👇 İşaret kapalı, diğer 3 parmak açık
            elif (finger_states_horizontal[0] == False and 
                  finger_states_horizontal[1] == False and 
                  finger_states_horizontal[2] == True and 
                  finger_states_horizontal[3] == True and 
                  finger_states_horizontal[4] == True):
                
                current_gesture = "VOLUME DOWN"
                gesture_emoji = "👇"
                current_gesture_color = (255, 165, 0)
                control_youtube("VOLUME DOWN")

                for tip_idx in [12, 16, 20]:
                    if tip_idx < len(landmarks):
                        cv2.circle(img, (landmarks[tip_idx][0], landmarks[tip_idx][1]), 12, (255, 165, 0), -1)
                
                last_gesture_time = current_time
                is_showing_gesture = True
                gesture_text = f"{gesture_emoji} {current_gesture}"
                gesture_color = current_gesture_color
                continue

            # FULL SCREEN: 👆 L-Gesture (işaret yukarı + başparmak yan)
            elif (finger_states_horizontal[0] == True and 
                  finger_states_vertical[1] == True and 
                  finger_states_horizontal[2] == False and 
                  finger_states_horizontal[3] == False and 
                  finger_states_horizontal[4] == False):
                
                current_gesture = "FULL SCREEN"
                gesture_emoji = "👆"
                current_gesture_color = (255, 0, 255)
                control_youtube("FULL SCREEN")

                if len(landmarks) > 8:
                    cv2.circle(img, (landmarks[4][0], landmarks[4][1]), 15, (255, 0, 255), -1)
                    cv2.circle(img, (landmarks[8][0], landmarks[8][1]), 15, (255, 0, 255), -1)
                
                last_gesture_time = current_time
                is_showing_gesture = True
                gesture_text = f"{gesture_emoji} {current_gesture}"
                gesture_color = current_gesture_color
                continue

            # HALF SCREEN: ✌️ Victory işareti (işaret+orta)
            elif (finger_states_horizontal[0] == False and 
                  finger_states_horizontal[1] == True and 
                  finger_states_horizontal[2] == True and 
                  finger_states_horizontal[3] == False and 
                  finger_states_horizontal[4] == False):
                
                current_gesture = "HALF SCREEN"
                gesture_emoji = "✌️"
                current_gesture_color = (0, 255, 255)
                control_youtube("HALF SCREEN")

                for tip_idx in [8, 12]:
                    if tip_idx < len(landmarks): 
                        cv2.circle(img, (landmarks[tip_idx][0], landmarks[tip_idx][1]), 15, (0, 255, 255), -1)
                
                last_gesture_time = current_time
                is_showing_gesture = True
                gesture_text = f"{gesture_emoji} {current_gesture}"
                gesture_color = current_gesture_color
                continue

            # NEXT VIDEO: 👉 2 parmak açık (işaret + orta), başparmak kapalı
            elif (finger_states_horizontal[0] == True and 
                  finger_states_horizontal[1] == True and 
                  finger_states_horizontal[2] == True and 
                  finger_states_horizontal[3] == False and 
                  finger_states_horizontal[4] == False):
                
                current_gesture = "NEXT VIDEO"
                gesture_emoji = "👉"
                current_gesture_color = (0, 215, 255)
                control_youtube("NEXT VIDEO")

                if len(landmarks) > 12:
                    cv2.circle(img, (landmarks[8][0], landmarks[8][1]), 15, (0, 215, 255), -1)
                    cv2.circle(img, (landmarks[12][0], landmarks[12][1]), 15, (0, 215, 255), -1)

                last_gesture_time = current_time
                is_showing_gesture = True
                gesture_text = f"{gesture_emoji} {current_gesture}"
                gesture_color = current_gesture_color
                continue

            # PREVIOUS VIDEO: 👎 Başparmak SOLA doğru (Diğerleri kapalı)
            # BURASI GÜNCELLENDİ: Artık başparmak sola bakmalı
            elif (finger_states_horizontal_and_negative[0] == True and  # Başparmak SOLA
                  finger_states_horizontal_and_negative[1] == False and # İşaret kapalı
                  finger_states_horizontal_and_negative[2] == False and # Orta kapalı
                  finger_states_horizontal_and_negative[3] == False and # Yüzük kapalı
                  finger_states_horizontal_and_negative[4] == False):   # Serçe kapalı
                
                current_gesture = "PREVIOUS VIDEO"
                gesture_emoji = "👎" # Sola anlamında
                current_gesture_color = (180, 105, 255)
                control_youtube("PREVIOUS VIDEO")

                if len(landmarks) > 4:
                    cv2.circle(img, (landmarks[4][0], landmarks[4][1]), 15, (180, 105, 255), -1)

                last_gesture_time = current_time
                is_showing_gesture = True
                gesture_text = f"{gesture_emoji} {current_gesture}"
                gesture_color = current_gesture_color
                continue

    # Ekrana Yazdırma İşlemleri
    cv2.putText(img, f"FPS: {int(fps)}", (10, 30), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)    

    cv2.putText(img, gesture_text, (10, 65), 
               cv2.FONT_HERSHEY_SIMPLEX, 1, gesture_color, 2)
    
    controls = ["PLAY", "PAUSE", "VOL+", "VOL-", "FULL", "HALF", "NEXT", "PREV"]
    for i, control in enumerate(controls):
        cv2.putText(img, control, (img.shape[1] - 150, 30 + i*25), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
    
    if current_gesture_emoji and current_gesture_text:
        cv2.putText(img, f"YouTube: {current_gesture_emoji}", 
                   (img.shape[1] - 200, img.shape[0] - 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)

    cv2.imshow("YouTube Hand Control", img)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        print("\n" + "=" * 60)
        print("👋 Program sonlandırıldı")
        print("=" * 60)
        break

cap.release()
cv2.destroyAllWindows()