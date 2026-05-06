import cv2
import mediapipe as mp
import socket
import threading
import os
import time
import numpy as np
from datetime import datetime

class ScreenshotReceiver:
    def __init__(self, sender_ip):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.mp_drawing = mp.solutions.drawing_utils
        
        # إعدادات الشبكة
        self.sender_ip = sender_ip
        self.port = 5001
        self.client_socket = None
        self.connected = False
        
        # حالة التطبيق
        self.receiving_screenshot = False
        self.screenshot_data = b""
        self.expected_size = 0
        self.received_size = 0
        self.current_filename = ""
        self.can_request = True  # السماح بطلب لقطات متعددة
        self.new_image_to_show = None # مسار الصورة الجديدة لعرضها
        
        # إيماءات اليد
        self.last_gesture_time = 0
        self.gesture_cooldown = 3
        
        print(f"🚀 Screenshot Receiver Started")
        print(f"📡 Connecting to sender: {self.sender_ip}")
        print("🖐️ OPEN HAND: Request screenshot from sender")
        print("Press 'Q' to quit\n")
        
        self.connect_to_sender()
    
    def connect_to_sender(self):
        """الاتصال بالمرسل"""
        try:
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.settimeout(5)
            self.client_socket.connect((self.sender_ip, self.port))
            self.connected = True
            
            print(f"✅ Connected to sender: {self.sender_ip}")
            self.last_action = f"Connected to {self.sender_ip}"
            
            # إعلان الاستعداد للمرسل
            self.client_socket.send("RECEIVER_READY".encode('utf-8'))
            
            # بدء استقبال البيانات في thread منفصل
            self.receive_thread = threading.Thread(target=self.receive_data)
            self.receive_thread.daemon = True
            self.receive_thread.start()
            
            return True
            
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            self.last_action = f"Connection failed: {str(e)}"
            return False
    
    def receive_data(self):
        """استقبال البيانات من المرسل"""
        while self.connected and self.client_socket:
            try:
                if self.receiving_screenshot:
                    # استقبال بيانات الصورة
                    data = self.client_socket.recv(4096)
                    if not data:
                        break
                    
                    self.screenshot_data += data
                    self.received_size += len(data)
                    
                    # عرض تقدم الاستقبال
                    progress = (self.received_size / self.expected_size) * 100
                    print(f"📥 Receiving: {progress:.1f}%", end='\r')
                    
                    # عند اكتمال الاستقبال
                    if self.received_size >= self.expected_size:
                        print(f"\n✅ Screenshot received completely!")
                        self.save_and_display_screenshot()
                
                else:
                    # استقبال الرسائل النصية
                    message = self.client_socket.recv(1024).decode('utf-8')
                    if not message:
                        break
                    
                    if message.startswith("SCREENSHOT|"):
                        # معلومات الصورة
                        _, filename, size = message.split('|')
                        self.current_filename = filename
                        self.expected_size = int(size)
                        self.receiving_screenshot = True
                        self.screenshot_data = b""
                        self.received_size = 0
                        
                        print(f"📥 Receiving screenshot: {filename} ({size} bytes)")
                        self.last_action = f"Receiving: {filename}"
                    
                    elif message == "NO_SCREENSHOT":
                        print("❌ Sender has no screenshot ready")
                        self.last_action = "No screenshot available"
                        self.can_request = True  # السماح بطلب مجدد
                        
            except socket.timeout:
                continue
            except Exception as e:
                if self.connected:
                    print(f"❌ Receive error: {e}")
                break
    
    def request_screenshot(self):
        """طلب لقطة الشاشة من المرسل"""
        if not self.connected:
            print("❌ Not connected to sender!")
            return False
        
        if not self.can_request:
            print("⏳ Already processing request...")
            return False
        
        try:
            self.client_socket.send("REQUEST_SCREENSHOT".encode('utf-8'))
            print("📨 Requesting screenshot from sender...")
            self.last_action = "Requesting screenshot"
            self.can_request = False  # منع طلبات متعددة متزامنة
            return True
            
        except Exception as e:
            print(f"❌ Request failed: {e}")
            self.last_action = f"Request failed: {str(e)}"
            self.can_request = True  
            return False
    
    def save_and_display_screenshot(self):
        """حفظ وعرض لقطة الشاشة المستقبلة"""
        try:
            # إنشاء مجلد screenshots إذا لم يكن موجوداً
            os.makedirs("received_screenshots", exist_ok=True)
            
            # حفظ الصورة
            filepath = os.path.join("received_screenshots", self.current_filename)
            with open(filepath, 'wb') as f:
                f.write(self.screenshot_data)
            
            print(f"✅ Screenshot saved: {filepath}")
            self.last_action = f"Saved: {self.current_filename}"
            
            # التجهيز للعرض في الـ thread الرئيسي
            self.new_image_to_show = filepath
            
            # إعادة تعيين حالة الاستقبال والسماح بطلبات جديدة فوراً
            self.receiving_screenshot = False
            self.screenshot_data = b""
            self.expected_size = 0
            self.received_size = 0
            self.can_request = True  # السماح بطلب لقطة جديدة فوراً
            
        except Exception as e:
            print(f"❌ Failed to save screenshot: {e}")
            self.last_action = f"Save failed: {str(e)}"
            self.can_request = True  # إعادة السماح بالطلب حتى في حالة الخطأ
            self.receiving_screenshot = False
    
    def display_screenshot(self, image_path):
        """عرض الصورة المستقبلة (يتم استدعاؤها من البرنامج الرئيسي)"""
        try:
            img = cv2.imread(image_path)
            if img is not None:
                # تصغير الصورة إذا كانت كبيرة
                h, w = img.shape[:2]
                max_width = 1200
                max_height = 800
                
                if w > max_width or h > max_height:
                    scale = min(max_width/w, max_height/h)
                    new_w, new_h = int(w*scale), int(h*scale)
                    img = cv2.resize(img, (new_w, new_h))
                
                # عرض الصورة في نافذة منفصلة دون إيقاف البرنامج
                cv2.imshow('Recv Image', img)
                print(f"🖼️ Showed latest screenshot: {os.path.basename(image_path)}")
                
            else:
                print("❌ Failed to load received image")
                
        except Exception as e:
            print(f"❌ Error displaying image: {e}")
    
    def is_open_hand(self, landmarks):
        """كشف اليد المفتوحة (طلب الصورة)"""
        tips_ids = [8, 12, 16, 20]
        
        for tip_id in tips_ids:
            tip_y = landmarks.landmark[tip_id].y
            pip_y = landmarks.landmark[tip_id - 2].y
            
            if tip_y > pip_y:
                return False
        
        return True
    
    def run(self):
        """تشغيل تطبيق المستقبل"""
        cap = cv2.VideoCapture(0)
        
        while True:
            ret, frame = cap.read()
            if not ret:
                print("❌ Cannot access camera")
                break
            
            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            results = self.hands.process(rgb_frame)
            
            current_gesture = "None"
            status = "Waiting for gesture..."
            current_time = time.time()
            
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    self.mp_drawing.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
                    
                    if self.is_open_hand(hand_landmarks):
                        current_gesture = "🖐️ OPEN HAND"
                        
                        if current_time - self.last_gesture_time > self.gesture_cooldown:
                            if self.connected and self.can_request:
                                if self.request_screenshot():
                                    status = "Screenshot REQUESTED!"
                                else:
                                    status = "Request failed!"
                            elif not self.connected:
                                status = "Not connected to sender!"
                            elif not self.can_request:
                                status = "Already processing..."
                            
                            self.last_gesture_time = current_time
            
            # معالجة عرض الصور الجديدة في Thread الرئيسي
            if self.new_image_to_show:
                self.display_screenshot(self.new_image_to_show)
                self.new_image_to_show = None
                
            # رسم الواجهة
            self.draw_interface(frame, current_gesture, status)
            
            cv2.imshow('Screenshot RECEIVER - 🖐️Request (You control receiving)', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r') and self.connected and self.can_request:
                # طلب لقطة بالضغط على R
                self.request_screenshot()
        
        # التنظيف
        self.connected = False
        if self.client_socket:
            self.client_socket.close()
        cap.release()
        cv2.destroyAllWindows()
        print("👋 Receiver stopped")
    
    def draw_interface(self, frame, gesture, status):
        """رسم واجهة المستخدم"""
        h, w = frame.shape[:2]
        
        # خلفية معلومات
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 220), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        # العنوان
        cv2.putText(frame, "SCREENSHOT RECEIVER", (20, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        
        # معلومات الاتصال
        connection_color = (0, 255, 0) if self.connected else (0, 0, 255)
        connection_status = "✅ Connected" if self.connected else "❌ Disconnected"
        cv2.putText(frame, f"Sender: {self.sender_ip}", (20, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(frame, f"Status: {connection_status}", (20, 90), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, connection_color, 2)
        
        # حالة الطلب
        request_status = "CAN REQUEST ✅" if self.can_request else "PROCESSING ⏳"
        request_color = (0, 255, 0) if self.can_request else (0, 165, 255)
        cv2.putText(frame, f"Request: {request_status}", (20, 120), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, request_color, 2)
        
        # الإيماءة والحالة
        cv2.putText(frame, f"Gesture: {gesture}", (20, 150), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        
        cv2.putText(frame, f"Action: {status}", (20, 180), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
        
        # حالة الاستقبال
        if self.receiving_screenshot:
            progress = (self.received_size / self.expected_size) * 100 if self.expected_size > 0 else 0
            receive_status = f"Receiving: {progress:.1f}%"
            cv2.putText(frame, receive_status, (20, 210), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        # آخر إجراء
        if self.last_action:
            cv2.putText(frame, f"Last: {self.last_action}", (w-400, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
        
        # التعليمات
        instructions = [
            "🖐️ OPEN HAND: Request screenshot from sender",
            "Press 'R' to manually request screenshot", 
            "You control when to receive screenshots",
            "Press Q to quit"
        ]
        
        y_offset = h - 100
        for instruction in instructions:
            cv2.putText(frame, instruction, (20, y_offset), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.35, (200, 200, 200), 1)
            y_offset += 20

def discover_sender():
    print("🔍 Searching for sender on the local network (Timeout: 10s)...")
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    udp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        udp_socket.bind(("", 5002))
    except Exception as e:
        print(f"❌ Could not bind to discovery port: {e}")
        return input("Enter sender IP address manually: ").strip()

    udp_socket.settimeout(1.0)
    
    start_time = time.time()
    while time.time() - start_time < 10: # محاولة لمدة 10 ثواني
        try:
            data, addr = udp_socket.recvfrom(1024)
            if data.decode('utf-8') == "SCREENSHOT_SENDER":
                print(f"✅ Sender found automatically at IP: {addr[0]}")
                udp_socket.close()
                return addr[0]
        except socket.timeout:
            print(".", end="", flush=True)
            continue
        except Exception:
            break
            
    udp_socket.close()
    print("\n⚠️ Could not find sender automatically (Firewall might be blocking).")
    manual_ip = input("👉 Please enter sender IP address manually: ").strip()
    return manual_ip

if __name__ == "__main__":
    print("🌐 Starting Auto-Discovery...")
    sender_ip = discover_sender()
    
    if not sender_ip:
        print("❌ No IP address provided. Exiting.")
        exit(1)
        
    receiver = ScreenshotReceiver(sender_ip)
    receiver.run()