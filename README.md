# SF Manual Tool V2

<p align="center">
  <img src="assets/icon.png" alt="SF Manual Tool V2" width="96">
</p>

เครื่องมือช่วย **ลงแพตช์** และ **ซ่อมแก้ไขปัญหา `A security file does not exist`** สำหรับเกม Special Force  
เผยแพร่โค้ดแบบ **Open Source** สามารถเปิดดูซอร์สโค้ดในหน้านี้ได้ทั้งหมด **ไม่มีการดักรหัสผ่าน ไม่มีไวรัส ปลอดภัย 100%** (ดึงไฟล์จากหน้าดาวน์โหลดทางการ `https://sf.myarenaonline.com/download` โดยตรง)

---

## ดาวน์โหลดไปใช้งาน (`.exe` / `.zip`)
- กดดาวน์โหลดตัวโปรแกรมสำเร็จรูปได้ที่หน้า **[GitHub Releases](https://github.com/TGZ66/SFTH_Manual_Tool_V2/releases/latest)**
- แตกไฟล์ (หากโหลดเป็น `.zip`) แล้วคลิกขวา **Run as administrator** เพื่อใช้งานได้ทันที

---

## โปรแกรมนี้ทำอะไรได้บ้าง? (2 ฟังก์ชันหลัก)

### 1. แก้ปัญหา `A security file does not exist`
<img src="assets/error_security_file.png" alt="A security file does not exist">

- ดาวน์โหลดเฉพาะไฟล์ `xldr_specialforce_th_loader_win32.exe` ที่ขาดหายหรือเสียหายจากแพตช์ `/sf/manual/` มาซ่อมให้โดยตรง **ไม่ต้องเสียเวลาโหลดแพตช์ทั้งไฟล์ใหญ่**
- หากเชื่อมต่อเซิร์ฟเวอร์ไม่ได้ จะค้นหาไฟล์จาก `.zip` สำรองภายในเครื่องให้อัตโนมัติ

### 2. โหลดและติดตั้ง Manual Patch แบบเต็ม (`/sf/manual/`)
- ดึงไฟล์ทั้งหมดจาก Manual Patch ล่าสุดบนเว็บทางการ มาติดตั้งลงโฟลเดอร์เกมให้อัตโนมัติ
- ตรวจสอบความถูกต้องของไฟล์ (`SHA-256` และขนาดไฟล์) ก่อนนำมาทับไฟล์จริงทุกไฟล์

---

## ความปลอดภัย (Open Source)
- โค้ดทั้งหมดเขียนด้วย Python อยู่ในไฟล์ [`main_v2.py`](main_v2.py) สามารถเปิดตรวจสอบได้ทุกบรรทัด
- ไม่มีการเก็บข้อมูลส่วนตัว ไม่มีการดักพาสเวิร์ด และไม่ส่งข้อมูลออกไปไหน
- เผยแพร่ภายใต้สัญญาอนุญาต [MIT License](LICENSE)

---

## สำหรับนักพัฒนา / ผู้ที่ต้องการรันหรือ Build จาก Source Code

1. **ติดตั้ง Library ที่จำเป็น** (Python 3.10+):
   ```bash
   pip install -r requirements.txt
   ```
2. **รันจาก Source Code**:
   ```bash
   python main_v2.py
   ```
   หรือดับเบิลคลิก `Run_v2.bat`
3. **Build เป็นไฟล์ `.exe` และ `.zip`**:
   ดับเบิลคลิก `build_release.bat` จะได้ไฟล์ `dist/main_v2.exe` และ `SF_Manual_Tool_V2.zip`
