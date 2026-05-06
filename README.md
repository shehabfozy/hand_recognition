# Hand Recognition Screenshot Transfer 🖐️📸

A real-time screenshot transfer application using MediaPipe hand tracking and Socket programming.

## Features
- **Auto-Discovery**: Receiver automatically finds the sender on the local network.
- **Hand Gesture Control**:
  - **✊ FIST (Sender)**: Capture a screenshot.
  - **🖐️ OPEN HAND (Receiver)**: Request and view the screenshot.
- **Multiple Transfers**: Send and receive as many screenshots as you want without restarting.
- **Python 3.12 Compatible**.

## Setup
1. Use Python 3.12.
2. Install dependencies:
   ```bash
   pip install opencv-python mediapipe pyautogui numpy
   ```
3. Run the Sender:
   ```bash
   python screenshot_sender_fixed.py
   ```
4. Run the Receiver:
   ```bash
   python screenshot_receiver_fixed.py
   ```

---

# نقل لقطات الشاشة بالتعرف على اليد 🖐️📸

تطبيق لنقل لقطات الشاشة في الوقت الفعلي باستخدام تتبع اليد من MediaPipe وبرمجة المقابس (Sockets).

## المميزات
- **الاكتشاف التلقائي**: يقوم المستقبل بالعثور على المرسل تلقائياً في الشبكة المحلية.
- **التحكم بإيماءات اليد**:
  - **✊ القيمة (المرسل)**: التقاط لقطة شاشة.
  - **🖐️ اليد المفتوحة (المستقبل)**: طلب وعرض لقطة الشاشة.
- **نقل متعدد**: إرسال واستقبال أي عدد من اللقطات دون الحاجة لإعادة تشغيل البرنامج.

## التشغيل
1. استخدم Python 3.12.
2. ثبت المكتبات المطلوبة.
3. شغل `screenshot_sender_fixed.py` على الجهاز المصدر.
4. شغل `screenshot_receiver_fixed.py` على الجهاز المستقبل.
