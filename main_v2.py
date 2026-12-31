import os
import re
import sys
import time
import zlib
import struct
import shutil
import winreg
import hashlib
import zipfile
import tempfile
import threading
import subprocess
import requests
import urllib.parse
from html.parser import HTMLParser
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox

GAME_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOAD_PAGE_URL = "https://sf.myarenaonline.com/download"
TARGET_EXE_NAME = "xldr_specialforce_th_loader_win32.exe"
REQUEST_HEADERS = {
    "User-Agent": "SF-Manual-Tool/2.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


class _LinkExtractor(HTMLParser):
    """Lightweight HTML link extractor that ignores scripts, styles, and media."""

    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            for attr, val in attrs:
                if attr.lower() == "href" and val:
                    self.links.append(val.strip())


class PatcherV2App:
    def __init__(self, root):
        self.root = root
        self.root.title("SF Manual Tool V2 - แก้ไข & ติดตั้งแพตช์")
        self.root.geometry("680x560")
        self.root.resizable(False, False)

        self.is_busy = False
        reg_path = self.get_sf_game_path()
        self.target_game_dir = reg_path if reg_path else GAME_DIR

        self.setup_ui()
        self.log("[*] SF Manual Tool V2 Ready.")
        self.log(f"[*] Target Directory: {self.target_game_dir}")

    def get_sf_game_path(self):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Dragonfly\SpecialForce") as key:
                install_path, _ = winreg.QueryValueEx(key, "InstallPath")
                return install_path
        except Exception:
            return ""

    def setup_ui(self):
        top_frame = ttk.LabelFrame(self.root, text="เครื่องมือแก้ไขและติดตั้งไฟล์ /sf/manual/", padding=(10, 10))
        top_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(top_frame, text=f"ตำแหน่งเกม: {self.target_game_dir}").grid(
            row=0, column=0, columnspan=2, padx=5, pady=5, sticky="w"
        )

        self.btn_recover_exe = ttk.Button(
            top_frame,
            text="แก้ A security file does not exist",
            command=self.start_recover_exe,
        )
        self.btn_recover_exe.grid(row=1, column=0, padx=5, pady=8, sticky="w")

        self.btn_install_all = ttk.Button(
            top_frame,
            text="ติดตั้งไฟล์ /sf/manual/ ทั้งหมด",
            command=self.start_install_manual_all,
        )
        self.btn_install_all.grid(row=1, column=1, padx=10, pady=8, sticky="w")

        prog_frame = ttk.LabelFrame(self.root, text="ความคืบหน้า", padding=(10, 10))
        prog_frame.pack(fill="x", padx=10, pady=5)

        self.lbl_current_file = ttk.Label(prog_frame, text="กำลังรอคำสั่ง")
        self.lbl_current_file.pack(anchor="w")

        self.progress_file = ttk.Progressbar(prog_frame, orient="horizontal", mode="determinate")
        self.progress_file.pack(fill="x", pady=5)

        self.lbl_overall = ttk.Label(prog_frame, text="ความคืบหน้าโดยรวม: 0/0")
        self.lbl_overall.pack(anchor="w")

        self.progress_overall = ttk.Progressbar(prog_frame, orient="horizontal", mode="determinate")
        self.progress_overall.pack(fill="x", pady=5)

        log_frame = ttk.LabelFrame(self.root, text="บันทึกระบบ", padding=(10, 10))
        log_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.log_area = scrolledtext.ScrolledText(
            log_frame,
            state="disabled",
            bg="#1e1e1e",
            fg="#ffb84d",
            font=("Consolas", 10),
        )
        self.log_area.pack(fill="both", expand=True)

    def _append_log(self, msg):
        if not hasattr(self, "log_area"):
            return
        self.log_area.config(state="normal")
        self.log_area.insert(tk.END, msg + "\n")
        self.log_area.see(tk.END)
        self.log_area.config(state="disabled")

    def log(self, msg):
        if threading.current_thread() is threading.main_thread():
            self._append_log(msg)
        else:
            self.root.after(0, lambda m=msg: self._append_log(m))

    def _set_ui_state(self, busy):
        self.is_busy = busy
        state = "disabled" if busy else "normal"
        self.root.after(0, lambda: self.btn_recover_exe.config(state=state))
        self.root.after(0, lambda: self.btn_install_all.config(state=state))

    def _update_progress(self, current_text=None, file_val=None, file_max=None, overall_text=None, overall_val=None, overall_max=None):
        def _apply():
            if current_text is not None:
                self.lbl_current_file.config(text=current_text)
            if file_max is not None:
                self.progress_file["maximum"] = max(1, file_max)
            if file_val is not None:
                self.progress_file["value"] = file_val
            if overall_text is not None:
                self.lbl_overall.config(text=overall_text)
            if overall_max is not None:
                self.progress_overall["maximum"] = max(1, overall_max)
            if overall_val is not None:
                self.progress_overall["value"] = overall_val

        if threading.current_thread() is threading.main_thread():
            _apply()
        else:
            self.root.after(0, _apply)

    def start_recover_exe(self):
        if self.is_busy:
            return
        self._set_ui_state(True)
        threading.Thread(target=self._worker_recover_exe, daemon=True).start()

    def start_install_manual_all(self):
        if self.is_busy:
            return
        self._set_ui_state(True)
        threading.Thread(target=self._worker_install_manual_all, daemon=True).start()

    def _worker_recover_exe(self):
        try:
            self._update_progress(
                current_text=f"กำลังกู้คืน {TARGET_EXE_NAME}...",
                file_val=0,
                file_max=100,
                overall_text="ความคืบหน้าโดยรวม: กำลังค้นหา...",
                overall_val=0,
                overall_max=1,
            )
            target_path = os.path.join(self.target_game_dir, TARGET_EXE_NAME)
            restored, source_info = self._recover_exe_primary(target_path)

            if not restored:
                restored, source_info = self._recover_exe_backup(target_path)

            if restored:
                self.log(f"[SUCCESS] EXE restored successfully. (Source: {source_info})")
                self._update_progress(
                    current_text="เสร็จสมบูรณ์",
                    file_val=100,
                    file_max=100,
                    overall_text="ความคืบหน้าโดยรวม: 1/1 (สำเร็จ)",
                    overall_val=1,
                    overall_max=1,
                )
                self.root.after(
                    0,
                    lambda src=source_info: messagebox.showinfo(
                        "สำเร็จ",
                        f"กู้คืนไฟล์ {TARGET_EXE_NAME} สำเร็จแล้ว\nแหล่งที่มา: {src}",
                    ),
                )
            else:
                self.log("[!] Failed to restore target EXE from both Primary and Backup plans.")
                self._update_progress(current_text="ไม่พบไฟล์เป้าหมาย", overall_text="ความคืบหน้าโดยรวม: ไม่สำเร็จ")
                self.root.after(
                    0,
                    lambda: messagebox.showwarning(
                        "กู้คืนไฟล์ไม่สำเร็จ",
                        f"ไม่พบไฟล์ {TARGET_EXE_NAME}\n"
                        "ไม่สามารถค้นหาหรือดาวน์โหลดไฟล์จาก /sf/manual/ (แผน 1) "
                        "และไม่พบในไฟล์ ZIP สำรองภายในเครื่อง (แผน 2)",
                    ),
                )
        finally:
            self._set_ui_state(False)

    def _worker_install_manual_all(self):
        try:
            self._update_progress(
                current_text="กำลังเชื่อมต่อเซิร์ฟเวอร์...",
                file_val=0,
                file_max=100,
                overall_text="ความคืบหน้าโดยรวม: เตรียมการ...",
                overall_val=0,
                overall_max=1,
            )
            with requests.Session() as session:
                direct_exe_urls, rar_urls, other_exe_urls = self._discover_manual_links(session)
                if not (other_exe_urls or rar_urls or direct_exe_urls):
                    self.log("[!] ไม่พบลิงก์แพตช์ใน /sf/manual/")
                    self.root.after(0, lambda: messagebox.showwarning("ไม่พบไฟล์", "ไม่พบแพตช์ใน /sf/manual/"))
                    return

                for url in other_exe_urls:
                    self.log(f"[MANUAL] Checking package: {os.path.basename(urllib.parse.urlparse(url).path)}")
                    ok, count_ok, count_total = self._install_all_from_sfqapk(url, session=session)
                    if ok:
                        self.log(f"[SUCCESS] ติดตั้งไฟล์ทั้งหมดสำเร็จ ({count_ok}/{count_total} ไฟล์)")
                        self.root.after(
                            0,
                            lambda a=count_ok, b=count_total: messagebox.showinfo(
                                "ติดตั้งสำเร็จ",
                                f"ติดตั้งไฟล์จาก /sf/manual/ สำเร็จ {a}/{b} ไฟล์",
                            ),
                        )
                        return

                for url in rar_urls + other_exe_urls:
                    if self._install_all_from_rar(url, session=session):
                        self.log("[SUCCESS] แตกไฟล์แพตช์ RAR สำเร็จ")
                        self.root.after(
                            0,
                            lambda: messagebox.showinfo("ติดตั้งสำเร็จ", "ติดตั้งไฟล์จาก /sf/manual/ สำเร็จแล้ว"),
                        )
                        return

                self.log("[!] ไม่สามารถติดตั้งไฟล์จาก /sf/manual/ ได้")
                self.root.after(
                    0,
                    lambda: messagebox.showwarning("ไม่สำเร็จ", "ไม่สามารถดาวน์โหลดหรือแตกไฟล์จาก /sf/manual/ ได้"),
                )
        finally:
            self._set_ui_state(False)

    # ------------------------------------------------------------------
    # HTTP & Link Discovery
    # ------------------------------------------------------------------
    def _http_get_with_retry(self, url, stream=False, timeout=10, max_retries=3, extra_headers=None, session=None):
        headers = dict(REQUEST_HEADERS)
        if extra_headers:
            headers.update(extra_headers)
        requester = session if session is not None else requests
        for attempt in range(1, max_retries + 1):
            try:
                resp = requester.get(
                    url,
                    headers=headers,
                    stream=stream,
                    timeout=timeout,
                    allow_redirects=True,
                )
                if resp.status_code in (200, 206):
                    return resp
                if resp.status_code == 404:
                    return None
                resp.raise_for_status()
            except requests.RequestException:
                if attempt < max_retries:
                    time.sleep(1.5 * attempt)
        return None

    def _extract_links_from_html(self, html_text, base_url):
        parser = _LinkExtractor()
        try:
            parser.feed(html_text)
        except Exception:
            pass
        raw_links = list(parser.links)
        for match in re.findall(r"""['"]([^'"\s<>]*?/sf/manual/[^'"\s<>]*)['"]""", html_text, re.IGNORECASE):
            raw_links.append(match)

        seen = set()
        resolved = []
        for link in raw_links:
            full_url = urllib.parse.urljoin(base_url, link)
            if full_url not in seen:
                seen.add(full_url)
                resolved.append(full_url)
        return resolved

    def _discover_manual_links(self, session):
        self.log("[PRIMARY] Connecting to SF Download Server...")
        resp = self._http_get_with_retry(DOWNLOAD_PAGE_URL, stream=False, timeout=10, max_retries=3, session=session)
        if resp is None:
            self.log("[PRIMARY] Failed to connect to download page.")
            return [], [], []

        self.log("[PRIMARY] Searching /sf/manual/...")
        initial_links = self._extract_links_from_html(resp.text, resp.url)
        manual_urls = [u for u in initial_links if "/sf/manual/" in u.lower()]

        candidate_files = []
        seen_files = set()
        visited_dirs = set()

        for url in manual_urls:
            parsed = urllib.parse.urlparse(url)
            path_lower = parsed.path.lower()
            if path_lower.endswith("/") or not os.path.splitext(path_lower)[1]:
                if url in visited_dirs:
                    continue
                visited_dirs.add(url)
                dir_resp = self._http_get_with_retry(url, stream=False, timeout=10, max_retries=2, session=session)
                if dir_resp is not None:
                    for sub_url in self._extract_links_from_html(dir_resp.text, dir_resp.url):
                        if sub_url not in seen_files:
                            seen_files.add(sub_url)
                            candidate_files.append(sub_url)
            else:
                if url not in seen_files:
                    seen_files.add(url)
                    candidate_files.append(url)

        direct_exe_urls = []
        rar_urls = []
        other_exe_urls = []

        for url in candidate_files:
            path = urllib.parse.unquote(urllib.parse.urlparse(url).path)
            fname = os.path.basename(path).lower()
            if fname == TARGET_EXE_NAME.lower():
                direct_exe_urls.append(url)
            elif fname.endswith(".rar"):
                rar_urls.append(url)
            elif fname.endswith(".exe"):
                other_exe_urls.append(url)

        return direct_exe_urls, rar_urls, other_exe_urls

    # ------------------------------------------------------------------
    # Plan 1: Primary Web Recovery
    # ------------------------------------------------------------------
    def _recover_exe_primary(self, target_path):
        with requests.Session() as session:
            direct_exe_urls, rar_urls, other_exe_urls = self._discover_manual_links(session)
            if not (direct_exe_urls or rar_urls or other_exe_urls):
                return False, ""

            self.log("[PRIMARY] Checking executable files...")

            for url in direct_exe_urls:
                self.log(f"[PRIMARY] Found direct EXE link: {url}")
                if self._download_and_verify_exe(url, target_path, session=session):
                    return True, url

            for url in rar_urls:
                self.log(f"[PRIMARY] Inspecting RAR archive: {os.path.basename(urllib.parse.urlparse(url).path)}")
                entries = self._list_remote_rar_entries(url, target_name=TARGET_EXE_NAME, session=session)
                matched_entry = self._find_target_in_names(entries)
                if matched_entry:
                    self.log(f"[PRIMARY] Target EXE found in RAR: {matched_entry}")
                    if self._download_and_extract_rar_exe(url, matched_entry, target_path, session=session):
                        return True, f"{url} -> {matched_entry}"

            for url in other_exe_urls:
                self.log(f"[PRIMARY] Inspecting SFX/EXE link: {os.path.basename(urllib.parse.urlparse(url).path)}")
                sfq_ok, sfq_detail = self._try_recover_from_sfqapk(url, target_path, session=session)
                if sfq_ok:
                    return True, sfq_detail
                entries = self._list_remote_rar_entries(url, scan_sfx=True, target_name=TARGET_EXE_NAME, session=session)
                matched_entry = self._find_target_in_names(entries)
                if matched_entry:
                    self.log(f"[PRIMARY] Target EXE found in SFX EXE: {matched_entry}")
                    if self._download_and_extract_rar_exe(url, matched_entry, target_path, session=session):
                        return True, f"{url} -> {matched_entry}"

            self.log("[PRIMARY] Target EXE not found.")
            return False, ""

    # ------------------------------------------------------------------
    # SFQAPK01 Support (Single EXE Range Recovery & Full Manual Install)
    # ------------------------------------------------------------------
    def _read_7bit_int(self, buf, pos):
        val = 0
        shift = 0
        while pos < len(buf):
            b = buf[pos]
            pos += 1
            val |= (b & 0x7F) << shift
            if not (b & 0x80):
                return val, pos
            shift += 7
            if shift >= 35:
                break
        return 0, pos

    def _read_dotnet_string(self, buf, pos):
        length, pos = self._read_7bit_int(buf, pos)
        if pos + length > len(buf):
            return "", len(buf)
        return buf[pos:pos + length].decode("utf-8", errors="replace"), pos + length

    def _fetch_sfqapk_toc(self, url, session=None):
        requester = session if session is not None else requests
        head_resp = requester.head(url, headers=REQUEST_HEADERS, timeout=10, allow_redirects=True)
        if head_resp.status_code != 200:
            return []
        total_size = int(head_resp.headers.get("Content-Length", 0) or 0)
        if total_size < 32:
            return []

        tail_data, is_partial = self._read_remote_range(url, total_size - 16, 16, timeout=10, session=session)
        if not is_partial or len(tail_data) != 16 or tail_data[8:] != b"SFQAPK01":
            return []

        toc_offset = struct.unpack_from("<Q", tail_data, 0)[0]
        if toc_offset >= total_size - 16:
            return []

        toc_len = (total_size - 16) - toc_offset
        if toc_len <= 0 or toc_len > 10 * 1024 * 1024:
            return []

        toc_data, toc_partial = self._read_remote_range(url, toc_offset, toc_len, timeout=15, session=session)
        if not toc_partial or len(toc_data) != toc_len:
            return []

        _, pos = self._read_dotnet_string(toc_data, 0)
        if pos + 4 > len(toc_data):
            return []
        entry_count = struct.unpack_from("<I", toc_data, pos)[0]
        pos += 4

        entries = []
        for _ in range(entry_count):
            if pos >= len(toc_data):
                break
            name, pos = self._read_dotnet_string(toc_data, pos)
            if pos + 64 > len(toc_data):
                break
            off, csz, usz = struct.unpack_from("<QQQ", toc_data, pos)
            pos += 24
            pos += 8
            sha256_expected = toc_data[pos:pos + 32]
            pos += 32
            entries.append((name, off, csz, usz, sha256_expected))
        return entries

    def _download_sfqapk_entry(self, url, entry, dest_path, session=None):
        entry_name, off, csz, usz, sha256_expected = entry
        tmp_path = dest_path + ".tmp"
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        try:
            range_end = off + csz - 1
            resp = self._http_get_with_retry(
                url,
                stream=True,
                timeout=30,
                max_retries=3,
                extra_headers={"Range": f"bytes={off}-{range_end}"},
                session=session,
            )
            if resp is None or resp.status_code != 206:
                if resp is not None:
                    resp.close()
                return False

            decompressor = zlib.decompressobj(-zlib.MAX_WBITS)
            hasher = hashlib.sha256()
            written = 0
            downloaded = 0

            self._update_progress(file_val=0, file_max=max(1, csz))
            try:
                with open(tmp_path, "wb") as out_f:
                    for chunk in resp.iter_content(chunk_size=32768):
                        if not chunk:
                            continue
                        downloaded += len(chunk)
                        self._update_progress(file_val=downloaded)
                        raw = decompressor.decompress(chunk)
                        if raw:
                            out_f.write(raw)
                            hasher.update(raw)
                            written += len(raw)
                    tail_raw = decompressor.flush()
                    if tail_raw:
                        out_f.write(tail_raw)
                        hasher.update(tail_raw)
                        written += len(tail_raw)
                    out_f.flush()
                    os.fsync(out_f.fileno())
            finally:
                resp.close()

            if downloaded != csz or written != usz:
                self.log(f"[!] Size mismatch for {entry_name} ({written}/{usz} bytes).")
                return False

            if hasher.digest() != sha256_expected:
                self.log(f"[!] SHA-256 verification failed for {entry_name}.")
                return False

            os.replace(tmp_path, dest_path)
            return True
        except Exception as e:
            self.log(f"[!] Error extracting {entry_name}: {e}")
            return False
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    def _try_recover_from_sfqapk(self, url, target_path, session=None):
        try:
            entries = self._fetch_sfqapk_toc(url, session=session)
            if not entries:
                return False, ""

            target_entry = None
            subfolder_entry = None
            for entry in entries:
                clean_name = entry[0].replace("\\", "/").strip("/")
                if clean_name.lower() == TARGET_EXE_NAME.lower():
                    target_entry = entry
                    break
                if subfolder_entry is None and os.path.basename(clean_name).lower() == TARGET_EXE_NAME.lower():
                    subfolder_entry = entry

            if target_entry is None:
                target_entry = subfolder_entry
            if target_entry is None:
                return False, ""

            self.log(f"[PRIMARY] Target EXE found in SFQAPK01: {target_entry[0]} ({target_entry[2] / 1048576:.2f} MB)")
            if not self._download_sfqapk_entry(url, target_entry, target_path, session=session):
                return False, ""

            if not self._is_valid_pe_exe(target_path):
                self.log("[PRIMARY] Extracted file failed PE integrity check.")
                return False, ""

            return True, f"{url} -> {target_entry[0]}"
        except Exception as e:
            self.log(f"[PRIMARY] SFQAPK01 error: {e}")
            return False, ""

    def _install_all_from_sfqapk(self, url, session=None):
        try:
            entries = self._fetch_sfqapk_toc(url, session=session)
            if not entries:
                return False, 0, 0

            total = len(entries)
            self.log(f"[MANUAL] พบไฟล์ทั้งหมด {total} ไฟล์ในแพตช์")
            self._update_progress(overall_val=0, overall_max=total, overall_text=f"ความคืบหน้าโดยรวม: 0/{total}")

            ok_count = 0
            for idx, entry in enumerate(entries, start=1):
                rel_name = entry[0].replace("\\", "/").strip("/")
                if not self._is_safe_rel_path(rel_name):
                    self.log(f"[!] ข้ามพาธไม่ปลอดภัย: {entry[0]}")
                    continue

                dest_path = os.path.join(self.target_game_dir, *rel_name.split("/"))
                self._update_progress(
                    current_text=f"กำลังติดตั้ง ({idx}/{total}): {rel_name}",
                    overall_text=f"ความคืบหน้าโดยรวม: {idx - 1}/{total}",
                )
                if self._download_sfqapk_entry(url, entry, dest_path, session=session):
                    ok_count += 1
                    self.log(f"[+] ติดตั้ง {rel_name} สำเร็จ")
                else:
                    self.log(f"[!] ติดตั้ง {rel_name} ไม่สำเร็จ")
                self._update_progress(overall_val=idx, overall_text=f"ความคืบหน้าโดยรวม: {idx}/{total}")

            return True, ok_count, total
        except Exception as e:
            self.log(f"[!] SFQAPK01 install error: {e}")
            return False, 0, 0

    def _install_all_from_rar(self, url, session=None):
        cli = self._find_rar_extractor_cli()
        if not cli:
            return False
        tmp_dir = tempfile.mkdtemp(prefix="sf_manual_rar_")
        archive_path = os.path.join(tmp_dir, "manual_patch.bin")
        try:
            self.log(f"[MANUAL] กำลังดาวน์โหลดแพตช์: {os.path.basename(urllib.parse.urlparse(url).path)}")
            resp = self._http_get_with_retry(url, stream=True, timeout=30, max_retries=3, session=session)
            if resp is None:
                return False
            total_size = int(resp.headers.get("Content-Length", 0) or 0)
            self._update_progress(file_val=0, file_max=max(1, total_size))
            downloaded = 0
            try:
                with open(archive_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=32768):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            if total_size > 0:
                                self._update_progress(file_val=downloaded)
                    f.flush()
                    os.fsync(f.fileno())
            finally:
                resp.close()

            self._update_progress(current_text="กำลังแตกไฟล์แพตช์...")
            cli_lower = os.path.basename(cli).lower()
            if "7z" in cli_lower:
                cmd = [cli, "x", "-y", f"-o{self.target_game_dir}", archive_path]
            else:
                cmd = [cli, "x", "-y", "-o+", archive_path, self.target_game_dir]
            proc = subprocess.run(cmd, capture_output=True, timeout=600)
            return proc.returncode == 0
        except Exception as e:
            self.log(f"[!] RAR install error: {e}")
            return False
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    # ------------------------------------------------------------------
    # Validation, RAR Helpers & Plan 2 Backup
    # ------------------------------------------------------------------
    def _is_valid_pe_exe(self, file_path):
        try:
            if not os.path.isfile(file_path):
                return False
            size = os.path.getsize(file_path)
            if size < 1024:
                return False
            with open(file_path, "rb") as f:
                dos_header = f.read(64)
                if len(dos_header) < 64 or dos_header[:2] != b"MZ":
                    return False
                e_lfanew = struct.unpack_from("<I", dos_header, 60)[0]
                if e_lfanew + 4 > size:
                    return False
                f.seek(e_lfanew)
                return f.read(4) == b"PE\x00\x00"
        except Exception:
            return False

    def _is_safe_rel_path(self, member_name):
        norm = member_name.replace("\\", "/")
        if not norm or norm.startswith("/") or ":" in norm:
            return False
        parts = [p for p in norm.split("/") if p]
        return ".." not in parts

    def _find_target_in_names(self, names):
        fallback = None
        for name in names:
            clean = name.replace("\\", "/").strip("/")
            if clean.lower() == TARGET_EXE_NAME.lower():
                return name
            if fallback is None and os.path.basename(clean).lower() == TARGET_EXE_NAME.lower():
                fallback = name
        return fallback

    def _download_and_verify_exe(self, url, target_path, session=None):
        tmp_path = target_path + ".tmp"
        try:
            resp = self._http_get_with_retry(url, stream=True, timeout=15, max_retries=3, session=session)
            if resp is None:
                return False
            expected_size = int(resp.headers.get("Content-Length", 0) or 0)
            downloaded = 0
            try:
                with open(tmp_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=16384):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                    f.flush()
                    os.fsync(f.fileno())
            finally:
                resp.close()

            if expected_size > 0 and downloaded != expected_size:
                return False
            if not self._is_valid_pe_exe(tmp_path):
                return False
            os.replace(tmp_path, target_path)
            return True
        except Exception as e:
            self.log(f"[PRIMARY] Download error: {e}")
            return False
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    def _read_remote_range(self, url, start, length, timeout=10, session=None):
        end = start + length - 1
        resp = self._http_get_with_retry(
            url,
            stream=True,
            timeout=timeout,
            max_retries=2,
            extra_headers={"Range": f"bytes={start}-{end}"},
            session=session,
        )
        if resp is None:
            return b"", False
        try:
            is_partial = (resp.status_code == 206)
            buf = bytearray()
            for chunk in resp.iter_content(chunk_size=16384):
                if not chunk:
                    continue
                buf.extend(chunk)
                if len(buf) >= length:
                    break
            return bytes(buf[:length]), is_partial
        finally:
            resp.close()

    def _list_remote_rar_entries(self, url, scan_sfx=False, target_name=None, session=None):
        try:
            probe_len = 1048576 if scan_sfx else 65536
            chunk, is_partial = self._read_remote_range(url, 0, probe_len, session=session)
            if not chunk:
                return []

            sig_rar4 = b"Rar!\x1a\x07\x00"
            sig_rar5 = b"Rar!\x1a\x07\x01\x00"
            rar_offset = chunk.find(sig_rar5)
            is_rar5 = True
            if rar_offset == -1:
                rar_offset = chunk.find(sig_rar4)
                is_rar5 = False

            if rar_offset == -1 and scan_sfx and is_partial:
                chunk2, _ = self._read_remote_range(url, probe_len - 16, probe_len, session=session)
                if chunk2:
                    rar_offset = chunk2.find(sig_rar5)
                    is_rar5 = True
                    if rar_offset == -1:
                        rar_offset = chunk2.find(sig_rar4)
                        is_rar5 = False
                    if rar_offset != -1:
                        rar_offset = (probe_len - 16) + rar_offset

            if rar_offset == -1:
                return []

            def read_at(offset, size):
                if offset >= 0 and offset + size <= len(chunk):
                    return chunk[offset:offset + size]
                if not is_partial:
                    return b""
                data, _ = self._read_remote_range(url, offset, size, session=session)
                return data

            if is_rar5:
                return self._parse_rar5_names(rar_offset + len(sig_rar5), read_at, target_name=target_name)
            return self._parse_rar4_names(rar_offset + len(sig_rar4), read_at, target_name=target_name)
        except Exception:
            return []

    def _read_vint(self, buf, pos):
        val = 0
        shift = 0
        while pos < len(buf):
            b = buf[pos]
            pos += 1
            val |= (b & 0x7F) << shift
            if not (b & 0x80):
                return val, pos
            shift += 7
        return 0, pos

    def _parse_rar4_names(self, offset, read_at, target_name=None):
        names = []
        pos = offset
        target_lower = target_name.lower() if target_name else None
        for _ in range(5000):
            hdr = read_at(pos, 7)
            if len(hdr) < 7:
                break
            _, head_type, head_flags, head_size = struct.unpack("<HBHH", hdr)
            if head_size < 7:
                break
            add_size = 0
            if (head_flags & 0x8000) or head_type == 0x74:
                extra = read_at(pos + 7, 4)
                if len(extra) < 4:
                    break
                add_size = struct.unpack("<I", extra)[0]
            if head_type == 0x7B:
                break
            if head_type == 0x74 and head_size >= 32:
                full_hdr = read_at(pos, head_size)
                if len(full_hdr) < head_size:
                    break
                name_size = struct.unpack_from("<H", full_hdr, 26)[0]
                name_off = 40 if (head_flags & 0x0100) else 32
                if head_flags & 0x0100 and head_size >= 40:
                    add_size |= (struct.unpack_from("<I", full_hdr, 32)[0] << 32)
                raw_name = full_hdr[name_off:name_off + name_size]
                if head_flags & 0x0200:
                    raw_name = raw_name.split(b"\x00", 1)[0]
                decoded = raw_name.decode("utf-8", errors="replace")
                names.append(decoded)
                if target_lower and os.path.basename(decoded.replace("\\", "/")).lower() == target_lower:
                    return names
            pos += head_size + add_size
        return names

    def _parse_rar5_names(self, offset, read_at, target_name=None):
        names = []
        pos = offset
        target_lower = target_name.lower() if target_name else None
        for _ in range(5000):
            head_start = read_at(pos, 16)
            if len(head_start) < 7:
                break
            hdr_size, p = self._read_vint(head_start, 4)
            if hdr_size == 0:
                break
            total_hdr_len = p + hdr_size
            full_hdr = read_at(pos, total_hdr_len)
            if len(full_hdr) < total_hdr_len:
                break
            cur = p
            head_type, cur = self._read_vint(full_hdr, cur)
            head_flags, cur = self._read_vint(full_hdr, cur)
            if head_flags & 0x0001:
                _, cur = self._read_vint(full_hdr, cur)
            data_size = 0
            if head_flags & 0x0002:
                data_size, cur = self._read_vint(full_hdr, cur)
            if head_type == 5:
                break
            if head_type == 2:
                file_flags, cur = self._read_vint(full_hdr, cur)
                _, cur = self._read_vint(full_hdr, cur)
                _, cur = self._read_vint(full_hdr, cur)
                if file_flags & 0x0002:
                    cur += 4
                if file_flags & 0x0004:
                    cur += 4
                _, cur = self._read_vint(full_hdr, cur)
                _, cur = self._read_vint(full_hdr, cur)
                name_len, cur = self._read_vint(full_hdr, cur)
                if cur + name_len <= len(full_hdr):
                    decoded = full_hdr[cur:cur + name_len].decode("utf-8", errors="replace")
                    names.append(decoded)
                    if target_lower and os.path.basename(decoded.replace("\\", "/")).lower() == target_lower:
                        return names
            pos += total_hdr_len + data_size
        return names

    def _find_rar_extractor_cli(self):
        candidates = [
            shutil.which("unrar"),
            shutil.which("rar"),
            shutil.which("7z"),
            r"C:\Program Files\WinRAR\UnRAR.exe",
            r"C:\Program Files (x86)\WinRAR\UnRAR.exe",
            r"C:\Program Files\7-Zip\7z.exe",
            r"C:\Program Files (x86)\7-Zip\7z.exe",
        ]
        for path in candidates:
            if path and os.path.isfile(path):
                return path
        return None

    def _download_and_extract_rar_exe(self, url, member_name, target_path, session=None):
        tmp_dir = tempfile.mkdtemp(prefix="sf_rar_")
        archive_path = os.path.join(tmp_dir, "archive.rar")
        tmp_exe = target_path + ".tmp"
        try:
            resp = self._http_get_with_retry(url, stream=True, timeout=20, max_retries=3, session=session)
            if resp is None:
                return False
            try:
                with open(archive_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=32768):
                        if chunk:
                            f.write(chunk)
                    f.flush()
                    os.fsync(f.fileno())
            finally:
                resp.close()

            extracted_path = None
            try:
                import rarfile
                with rarfile.RarFile(archive_path) as rf:
                    with rf.open(member_name) as src, open(tmp_exe, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                        dst.flush()
                        os.fsync(dst.fileno())
                    extracted_path = tmp_exe
            except Exception:
                extracted_path = None

            if extracted_path is None:
                cli = self._find_rar_extractor_cli()
                if cli:
                    out_dir = os.path.join(tmp_dir, "out")
                    os.makedirs(out_dir, exist_ok=True)
                    cli_lower = os.path.basename(cli).lower()
                    for member_arg in (member_name, member_name.replace("/", "\\")):
                        if "7z" in cli_lower:
                            cmd = [cli, "e", "-y", f"-o{out_dir}", archive_path, member_arg]
                        else:
                            cmd = [cli, "e", "-y", "-o+", archive_path, member_arg, out_dir]
                        proc = subprocess.run(cmd, capture_output=True, timeout=300)
                        if proc.returncode == 0:
                            for root_dir, _, files in os.walk(out_dir):
                                for fn in files:
                                    if fn.lower() == TARGET_EXE_NAME.lower():
                                        shutil.copy2(os.path.join(root_dir, fn), tmp_exe)
                                        extracted_path = tmp_exe
                                        break
                        if extracted_path is not None:
                            break

            if not extracted_path or not self._is_valid_pe_exe(tmp_exe):
                return False

            os.replace(tmp_exe, target_path)
            return True
        except Exception as e:
            self.log(f"[PRIMARY] RAR extraction error: {e}")
            return False
        finally:
            if os.path.exists(tmp_exe):
                try:
                    os.remove(tmp_exe)
                except OSError:
                    pass
            shutil.rmtree(tmp_dir, ignore_errors=True)

    def _zip_sort_key(self, zip_path):
        stem = os.path.splitext(os.path.basename(zip_path))[0]
        nums = re.findall(r"\d+", stem)
        is_pure_ver = 1 if stem.isdigit() else 0
        ver_num = int(nums[-1]) if nums else 0
        try:
            mtime = os.path.getmtime(zip_path)
        except OSError:
            mtime = 0.0
        return (is_pure_ver, ver_num, mtime)

    def _recover_exe_backup(self, target_path):
        self.log("[BACKUP] Starting local ZIP search...")
        search_dirs = [GAME_DIR]
        if os.path.normcase(os.path.abspath(self.target_game_dir)) != os.path.normcase(os.path.abspath(GAME_DIR)):
            search_dirs.append(self.target_game_dir)

        zip_files = []
        seen_paths = set()
        for folder in search_dirs:
            if not os.path.isdir(folder):
                continue
            try:
                for entry in os.listdir(folder):
                    if entry.lower().endswith(".zip"):
                        full_path = os.path.join(folder, entry)
                        norm_path = os.path.normcase(os.path.abspath(full_path))
                        if os.path.isfile(full_path) and norm_path not in seen_paths:
                            seen_paths.add(norm_path)
                            zip_files.append(full_path)
            except OSError:
                continue

        zip_files.sort(key=self._zip_sort_key, reverse=True)
        self.log(f"[BACKUP] Found {len(zip_files)} ZIP archives.")
        if not zip_files:
            return False, ""

        for zip_path in zip_files:
            zip_name = os.path.basename(zip_path)
            self.log(f"[BACKUP] Checking newest archive: {zip_name}")
            if not zipfile.is_zipfile(zip_path):
                continue

            tmp_path = target_path + ".tmp"
            try:
                with zipfile.ZipFile(zip_path, "r") as z:
                    target_info = None
                    subfolder_info = None
                    for info in z.infolist():
                        if info.is_dir() or not self._is_safe_rel_path(info.filename):
                            continue
                        clean = info.filename.replace("\\", "/").strip("/")
                        if clean.lower() == TARGET_EXE_NAME.lower():
                            target_info = info
                            break
                        if subfolder_info is None and os.path.basename(clean).lower() == TARGET_EXE_NAME.lower():
                            subfolder_info = info

                    if target_info is None:
                        target_info = subfolder_info
                    if target_info is None:
                        continue

                    self.log("[BACKUP] Target EXE found!")
                    self.log("[BACKUP] Extracting target executable...")

                    extracted_bytes = 0
                    with z.open(target_info, "r") as src, open(tmp_path, "wb") as dst:
                        while True:
                            buf = src.read(32768)
                            if not buf:
                                break
                            dst.write(buf)
                            extracted_bytes += len(buf)
                        dst.flush()
                        os.fsync(dst.fileno())

                    if target_info.file_size > 0 and extracted_bytes != target_info.file_size:
                        continue
                    if not self._is_valid_pe_exe(tmp_path):
                        continue

                    os.replace(tmp_path, target_path)
                    return True, zip_name
            except Exception as e:
                self.log(f"[BACKUP] Error reading {zip_name}: {e}")
                continue
            finally:
                if os.path.exists(tmp_path):
                    try:
                        os.remove(tmp_path)
                    except OSError:
                        pass

        return False, ""


if __name__ == "__main__":
    import ctypes

    def is_admin():
        try:
            return ctypes.windll.shell32.IsUserAnAdmin()
        except Exception:
            return False

    if not is_admin():
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, f'"{os.path.abspath(__file__)}"', None, 1
        )
        sys.exit()

    root = tk.Tk()
    root.configure(bg="#2b2b2b")
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("TLabel", background="#2b2b2b", foreground="#e0e0e0")
    style.configure("TButton", background="#ff8c00", foreground="#000000")
    style.map("TButton", background=[("active", "#ffa733")])
    style.configure("TProgressbar", background="#ff8c00", troughcolor="#333333")

    root.lift()
    root.attributes("-topmost", True)
    root.after_idle(root.attributes, "-topmost", False)
    root.focus_force()

    app = PatcherV2App(root)
    root.mainloop()
