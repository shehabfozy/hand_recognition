import cv2
import mediapipe as mp
import socket
import threading
import os
import time
import pyautogui
import numpy as np
from datetime import datetime

class ScreenshotSender:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.mp_drawing = mp.solutions.drawing_utils
        
        # إعدادات الشبكة
        self.server_ip = '0.0.0.0'
        self.port = 5001
        self.server_socket = None
        self.client_socket = None
        self.server_running = False
        self.server_thread = None
        
        # حالة التطبيق
        self.screenshot_ready = False
        self.screenshot_data = None
        self.screenshot_filename = None
        self.last_action = ""
        self.receiver_ready = False  # حالة استعداد المستقبل
        
        # إيماءات اليد
        self.last_gesture_time = 0
        self.gesture_cooldown = 2
        
        print("🚀 Screenshot Sender Started")
        print("📸 This device will CAPTURE screenshots")
        print("✊ FIST: Capture screenshot")
        print("📡 Broadcasting IP and waiting for receiver...")
        print("Press 'Q' to quit\n")
        
        self.start_server()
        self.start_broadcasting()
    
    def start_server(self):
        """بدء خادم انتظار المستقبل"""
        def server_thread():
            try:
                self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                self.server_socket.bind((self.server_ip, self.port))
                self.server_socket.listen(1)
                self.server_socket.settimeout(1)
                
                self.server_running = True
                print("📡 Waiting for receiver to connect...")
                print(f"📍 Receiver should connect to: {self.get_local_ip()}")
                
                while self.server_running:
                    try:
                        client_socket, address = self.server_socket.accept()
                        self.client_socket = client_socket
                        print(f"✅ Receiver connected: {address[0]}")
                        self.last_action = f"Connected: {address[0]}"
                        
                        # بدء استقبال طلبات المستقبل
                        self.handle_receiver_requests()
                        
                    except socket.timeout:
                        continue
                    except Exception as e:
                        if self.server_running:
                            print(f"❌ Server error: {e}")
                        continue
                
                self.server_socket.close()
                print("📡 Server stopped")
                
            except Exception as e:
                print(f"❌ Failed to start server: {e}")
        
        self.server_thread = threading.Thread(target=server_thread)
        self.server_thread.daemon = True
        self.server_thread.start()
    
    def get_local_ip(self):
        """الحصول على عنوان IP المحلي"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "127.0.0.1"
    
    def handle_receiver_requests(self):
        """معالجة طلبات المستقبل"""
        try:
            while self.server_running and self.client_socket:
                # استقبال طلب من المستقبل
                request = self.client_socket.recv(1024).decode('utf-8')
                if not request:
                    break
                
                if request == "RECEIVER_READY":
                    print("📨 Receiver is READY - Waiting for screenshot...")
                    self.receiver_ready = True
                    self.last_action = "Receiver READY for screenshot"
                    
                elif request == "REQUEST_SCREENSHOT":
                    if self.screenshot_ready:
                        print("📨 Receiver requested screenshot - SENDING...")
                        self.send_screenshot()
                    else:
                        print("❌ Receiver requested but no screenshot ready")
                        self.client_socket.send("NO_SCREENSHOT".encode('utf-8'))
                        self.last_action = "No screenshot to send"
                
        except Exception as e:
            print(f"❌ Request handling error: {e}")
            if self.client_socket:
                self.client_socket.close()
                self.client_socket = None
            self.receiver_ready = False
    
    def capture_screenshot(self):
        """التقاط لقطة الشاشة"""
        try:
            print("📸 Capturing screenshot...")
            screenshot = pyautogui.screenshot()
            
            # تحويل الصورة إلى بيانات
            img_array = np.array(screenshot)
            img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
            
            # ضغط الصورة
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 85]
            success, encoded_img = cv2.imencode('.jpg', img_array, encode_param)
            
            if success:
                self.screenshot_data = encoded_img.tobytes()
                self.screenshot_filename = f"screenshot_{datetime.now().strftime('%H%M%S')}.jpg"
                self.screenshot_ready = True
                
                print("✅ Screenshot captured and ready to send")
                self.last_action = "Screenshot CAPTURED - Ready for receiver"
                return True
            else:
                print("❌ Failed to encode screenshot")
                self.last_action = "Screenshot capture failed"
                return False
                
        except Exception as e:
            print(f"❌ Screenshot capture failed: {e}")
            self.last_action = f"Capture failed: {str(e)}"
            return False
    
    def send_screenshot(self):
        """إرسال لقطة الشاشة إلى المستقبل"""
        if not self.screenshot_ready or not self.screenshot_data:
            print("❌ No screenshot ready to send")
            if self.client_socket:
                self.client_socket.send("NO_SCREENSHOT".encode('utf-8'))
            return False
        
        try:
            if not self.client_socket:
                print("❌ No receiver connected")
                return False
            
            print(f"📤 Sending screenshot ({len(self.screenshot_data)} bytes)...")
            
            # إرسال معلومات الصورة
            file_info = f"SCREENSHOT|{self.screenshot_filename}|{len(self.screenshot_data)}"
            self.client_socket.send(file_info.encode('utf-8'))
            time.sleep(0.1)
            
            # إرسال بيانات الصورة
            total_sent = 0
            chunk_size = 4096
            
            for i in range(0, len(self.screenshot_data), chunk_size):
                chunk = self.screenshot_data[i:i + chunk_size]
                self.client_socket.send(chunk)
                total_sent += len(chunk)
                # عرض تقدم الإرسال
                progress = (total_sent / len(self.screenshot_data)) * 100
                print(f"📤 Progress: {progress:.1f}%", end='\r')
            
            print(f"\n✅ Screenshot sent successfully ({total_sent} bytes)")
            self.last_action = f"Screenshot SENT - {total_sent} bytes"
            
            # إعادة تعيين الحالة للسماح بالتقاط لقطة جديدة
            self.screenshot_ready = False
            self.screenshot_data = None
            self.receiver_ready = False
            
            return True
            
        except Exception as e:
            print(f"❌ Send failed: {e}")
            self.last_action = f"Send failed: {str(e)}"
            return False
    
    def start_broadcasting(self):
        """نشر عنوان IP عبر الشبكة لاكتشافه تلقائياً من قبل المستقبل"""
        def broadcast_thread():
            udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
            udp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            message = "SCREENSHOT_SENDER".encode('utf-8')
            print(f"📡 Broadcast started on port 5002...")
            while self.server_running:
                try:
                    # إرسال إلى العنوان العام والعنوان الخاص بويندوز لضمان الوصول
                    udp_socket.sendto(message, ('<broadcast>', 5002))
                    udp_socket.sendto(message, ('255.255.255.255', 5002))
                except Exception as e:
                    print(f"⚠️ Broadcast warning: {e}")
                time.sleep(1) # زيادة التكرار لسرعة الاكتشاف
            udp_socket.close()
            
        threading.Thread(target=broadcast_thread, daemon=True).start()

    def is_closed_fist(self, landmarks):
        """كشف القبضة المغلقة (التقاط الشاشة)"""
        tips_ids = [8, 12, 16, 20]
        
        for tip_id in tips_ids:
            tip_y = landmarks.landmark[tip_id].y
            pip_y = landmarks.landmark[tip_id - 2].y
            
            if tip_y < pip_y:
                return False
        
        return True
    
    def run(self):
        """تشغيل تطبيق المرسل"""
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
            status = "Waiting..."
            current_time = time.time()
            
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    self.mp_drawing.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
                    
                    if self.is_closed_fist(hand_landmarks):
                        current_gesture = "✊ FIST"
                        
                        if current_time - self.last_gesture_time > self.gesture_cooldown:
                            if self.capture_screenshot():
                                status = "Screenshot CAPTURED!"
                            else:
                                status = "Capture failed!"
                            self.last_gesture_time = current_time
            
            # رسم الواجهة
            self.draw_interface(frame, current_gesture, status)
            
            cv2.imshow('Screenshot SENDER - ✊Capture (Receiver controls receiving)', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        # التنظيف
        self.server_running = False
        if self.client_socket:
            self.client_socket.close()
        if self.server_socket:
            self.server_socket.close()
        cap.release()
        cv2.destroyAllWindows()
        print("👋 Sender stopped")
    
    def draw_interface(self, frame, gesture, status):
        """رسم واجهة المستخدم"""
        h, w = frame.shape[:2]
        
        # خلفية معلومات
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 220), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        # العنوان
        cv2.putText(frame, "SCREENSHOT SENDER", (20, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
        
        # معلومات الاتصال
        cv2.putText(frame, f"IP: {self.get_local_ip()}:{self.port}", (20, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        connection_status = "✅ Connected" if self.client_socket else "❌ Waiting for receiver"
        cv2.putText(frame, f"Status: {connection_status}", (20, 90), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0) if self.client_socket else (0, 0, 255), 2)
        
        # حالة المستقبل
        receiver_status = "READY ✊" if self.receiver_ready else "NOT READY"
        receiver_color = (0, 255, 0) if self.receiver_ready else (0, 0, 255)
        cv2.putText(frame, f"Receiver: {receiver_status}", (20, 120), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, receiver_color, 2)
        
        # الإيماءة والحالة
        cv2.putText(frame, f"Gesture: {gesture}", (20, 150), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        
        cv2.putText(frame, f"Action: {status}", (20, 180), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
        
        # حالة لقطة الشاشة
        screenshot_status = "READY 📸" if self.screenshot_ready else "NOT READY"
        color = (0, 255, 0) if self.screenshot_ready else (0, 0, 255)
        cv2.putText(frame, f"Screenshot: {screenshot_status}", (20, 210), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        # آخر إجراء
        if self.last_action:
            cv2.putText(frame, f"Last: {self.last_action}", (w-400, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
        
        # التعليمات
        instructions = [
            "✊ FIST: Capture screenshot",
            "Receiver uses OPEN HAND to request screenshot", 
            "You capture, receiver controls receiving",
            "Press Q to quit"
        ]
        
        y_offset = h - 100
        for instruction in instructions:
            cv2.putText(frame, instruction, (20, y_offset), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.35, (200, 200, 200), 1)
            y_offset += 20

if __name__ == "__main__":
    try:
        import pyautogui
    except ImportError:
        print("❌ Installing pyautogui...")
        os.system("pip install pyautogui")
        import pyautogui
    
    sender = ScreenshotSender()
    sender.run()