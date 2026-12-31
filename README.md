# SF Manual Tool V2

<p align="center">
  <img src="assets/icon.png" alt="SF Manual Tool V2" width="96">
</p>

เครื่องมือ Open Source สำหรับซ่อมแซมและติดตั้งแพตช์จาก `/sf/manual/` บนหน้าดาวน์โหลดอย่างเป็นทางการ (`https://sf.myarenaonline.com/download`) รวมถึงแก้ไขปัญหา **`A security file does not exist`** (`xldr_specialforce_th_loader_win32.exe`)

## ดาวน์โหลดไฟล์สำเร็จรูป (`.exe` / `.zip`)
- ดาวน์โหลดเวอร์ชันล่าสุดได้ที่หน้า **[GitHub Releases](https://github.com/TGZ66/SFTH_Manual_Tool_V2/releases/latest)**

## ตัวอย่างปัญหาที่แก้ไขได้
<img src="assets/error_security_file.png" alt="A security file does not exist">

## คุณสมบัติหลัก
- **แก้ `A security file does not exist`**:
  - **แผนที่ 1 (Primary)**: ค้นหาลิงก์ `/sf/manual/` จากหน้า Download โดยตรง (ไม่โหลด CSS/JS/รูปภาพ) รองรับทั้งไฟล์ `.exe` โดยตรง, แพ็กเกจ `SFQAPK01` (ดึงเฉพาะช่วง Byte Range ของไฟล์เป้าหมาย ไม่ต้องโหลดทั้งไฟล์ 900+ MB), และ RAR/SFX RAR
  - **แผนที่ 2 (Backup)**: ค้นหาไฟล์จาก `.zip` สำรองภายในเครื่อง (เรียงจากใหม่ไปเก่าโดยไม่แตกทั้งไฟล์)
- **ติดตั้งไฟล์ `/sf/manual/` ทั้งหมด**: ดาวน์โหลดและติดตั้งไฟล์ทั้งหมดจากแพ็กเกจ Manual Patch ลงโฟลเดอร์เกม พร้อมตรวจสอบขนาด, `SHA-256`, `PE Header`, และป้องกัน Path Traversal
- **GUI ไม่ค้าง**: ทำงานใน Background Thread และอัปเดตหน้าจอผ่าน `root.after()`

---

## การใช้งานจาก Source Code (Open Source)

### 1. ติดตั้ง Dependencies
ต้องใช้ Python 3.10+ (พร้อม Tkinter) และไลบรารีใน `requirements.txt`:
```bash
pip install -r requirements.txt
```

### 2. รันโปรแกรม
```bash
python main_v2.py
```
หรือดับเบิลคลิกที่ `Run_v2.bat` (ต้องใช้สิทธิ์ Administrator เพื่อเขียนไฟล์ลงโฟลเดอร์เกม)

---

## การ Build เป็นไฟล์ `.exe` และ `.zip` สำหรับ GitHub Releases

1. รันสคริปต์ **`build_release.bat`** (หรือรันคำสั่งด้านล่าง):
   ```bash
   pip install -r requirements.txt pyinstaller
   pyinstaller --clean main_v2.spec
   ```
2. ไฟล์ที่ได้:
   - `dist/main_v2.exe` — ไฟล์ `.exe` แบบ Standalone
   - `SF_Manual_Tool_V2.zip` — ไฟล์ `.zip` สำหรับอัปโหลดขึ้นหน้า **GitHub Releases**

---

## โครงสร้างโฟลเดอร์ V2 สำหรับอัปโหลดขึ้น GitHub
```text
V2/
├── .gitignore          # ป้องกันการ commit ไฟล์ build/dist/.exe/.zip ขึ้น Git
├── LICENSE             # สัญญาอนุญาตแบบ MIT (Open Source)
├── README.md           # คู่มือการใช้งานและการ Build
├── requirements.txt    # รายการ Python packages ที่ต้องใช้
├── main_v2.py          # ซอร์สโค้ดหลัก V2
├── main_v2.spec        # ไฟล์ตั้งค่า PyInstaller
├── icon.ico            # ไอคอนโปรแกรม
├── Run_v2.bat          # สคริปต์รันโปรแกรมจาก Python
└── build_release.bat   # สคริปต์ Build .exe และแพ็กเป็น .zip สำหรับ Release
```

## หมายเหตุสำหรับการเผยแพร่บน GitHub
- **Source Code**: Push เฉพาะไฟล์โค้ด, `.spec`, `.bat`, `README.md`, `requirements.txt`, `LICENSE`, `.gitignore` และ `icon.ico` (`.gitignore` จะกัน `build/`, `dist/`, `*.exe`, `*.zip` ออกให้อัตโนมัติ)
- **ไฟล์ `.exe` และ `.zip`**: ให้อัปโหลด `dist/main_v2.exe` และ `SF_Manual_Tool_V2.zip` ไปไว้ในแท็บ **Releases -> Draft a new release** บน GitHub แทนการ commit ลงใน repo โดยตรง
- **License**: เผยแพร่ภายใต้สัญญาอนุญาต [MIT License](LICENSE)
