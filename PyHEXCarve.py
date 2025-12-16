import hashlib
import datetime
import os
import re
import pandas as pd
import matplotlib.pyplot as plt
import sys
import math
from collections import Counter

# Optional: filetype for additional verification if installed
try:
    import filetype
except ImportError:
    filetype = None

# ANSI colors for better readability (CLI only)
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

class PyHEXCarve:
    def __init__(self, output_folder="Carved_Output", log_folder="Logs", log_callback=None):
        self.output_folder = output_folder
        self.log_folder = log_folder
        self.log_callback = log_callback # Function to call with log messages (for GUI)
        
        # Magic Numbers (Signatures) - Reference: Wikipedia "List of file signatures"
        # Format: 'LABEL': {'header': b'...', 'footer': b'...', 'ext': '...'}
        # Note: 'footer': None implies detection-only in standard mode, OR tool logic update required.
        self.signatures = {
            # --- IMAGES ---
            'JPEG':   {'header': b'\xFF\xD8\xFF', 'footer': b'\xFF\xD9', 'ext': 'jpg'},
            'PNG':    {'header': b'\x89\x50\x4E\x47\x0D\x0A\x1A\x0A', 'footer': b'\x49\x45\x4E\x44\xAE\x42\x60\x82', 'ext': 'png'},
            'GIF87a': {'header': b'\x47\x49\x46\x38\x37\x61', 'footer': b'\x00\x3B', 'ext': 'gif'},
            'GIF89a': {'header': b'\x47\x49\x46\x38\x39\x61', 'footer': b'\x00\x3B', 'ext': 'gif'},
            'BMP':    {'header': b'\x42\x4D', 'footer': None, 'ext': 'bmp'},
            'TIFF_LE':{'header': b'\x49\x49\x2A\x00', 'footer': None, 'ext': 'tif'},
            'TIFF_BE':{'header': b'\x4D\x4D\x00\x2A', 'footer': None, 'ext': 'tif'},
            
            # --- DOCUMENTS ---
            'PDF':    {'header': b'\x25\x50\x44\x46', 'footer': b'\x25\x25\x45\x4F\x46', 'ext': 'pdf'},
            # RTF Footer '}' is too generic and causes false positives in orphan scan. 
            # We rely on Header detection for RTF.
            'RTF':    {'header': b'\x7B\x5C\x72\x74\x66\x31', 'footer': None, 'ext': 'rtf'}, 
            
            # --- ARCHIVES / CONTAINERS ---
            # ZIP signature covers: .zip, .jar, .odt, .docx, .xlsx, .pptx, .apk
            'ZIP_ARCHIVE': {'header': b'\x50\x4B\x03\x04', 'footer': b'\x50\x4B\x05\x06', 'ext': 'zip'},
            'RAR':    {'header': b'\x52\x61\x72\x21\x1A\x07\x00', 'footer': None, 'ext': 'rar'},
            '7Z':     {'header': b'\x37\x7A\xBC\xAF\x27\x1C', 'footer': None, 'ext': '7z'},
            'GZIP':   {'header': b'\x1F\x8B', 'footer': None, 'ext': 'gz'},
            'TAR':    {'header': b'\x75\x73\x74\x61\x72\x00\x30\x30', 'footer': None, 'ext': 'tar'},
            
            # --- MEDIA ---
            'MP3_ID3':{'header': b'\x49\x44\x33', 'footer': None, 'ext': 'mp3'},
            'MP4_ISO':{'header': b'\x66\x74\x79\x70\x69\x73\x6F\x6D', 'footer': None, 'ext': 'mp4'}, 
            'AVI':    {'header': b'\x52\x49\x46\x46', 'footer': None, 'ext': 'avi'},
            'WAV':    {'header': b'\x52\x49\x46\x46', 'footer': None, 'ext': 'wav'}, 
            
            # --- EXECUTABLES ---
            'EXE_PE': {'header': b'\x4D\x5A', 'footer': None, 'ext': 'exe'},
            'ELF':    {'header': b'\x7F\x45\x4C\x46', 'footer': None, 'ext': ''},
        }
        self.results = []
        
        # Ensure directories exist
        os.makedirs(output_folder, exist_ok=True)
        os.makedirs(log_folder, exist_ok=True)

        # Enable ANSI support in Windows (for older versions/cmd)
        os.system('color')

    def log(self, message, color=None, end="\n"):
        """
        Dual logging: Sends to GUI callback (clean text) AND prints to CLI (colored).
        """
        # 1. Print to CLI with Colors
        if color:
            print(f"{color}{message}{Colors.ENDC}", end=end)
        else:
            print(message, end=end)
            
        # 2. Send to GUI (Strip ANSI implies just sending the raw message)
        # We don't send the 'end' char usually, as GUI textboxes append newlines automatically or manually.
        if self.log_callback:
            # Simple clean message for GUI
            self.log_callback(message)

    def print_banner(self):
        banner = r"""
  ____        _   _ _______  _______                         
 |  _ \ _   _| | | | ____\ \/ / ____|__ _ _ ____   ___ 
 | |_) | | | | |_| |  _|  \  / |   / _` | '__\ \ / / _ \
 |  __/| |_| |  _  | |___ /  \ |__| (_| | |   \ V /  __/
 |_|    \__, |_| |_|_____/_/\_\____\__,_|_|    \_/ \___|
        |___/                                           
        -- PyHEXCarve: FORENSIC FILE CARVER & ANALYZER --
        """
        self.log(banner, Colors.CYAN)

    def calculate_hash(self, file_path):
        """Calculates SHA256 hash of the input file for CoC."""
        self.log("[*] Phase 1: Chain of Custody", Colors.BLUE)
        self.log(f"    Hashing file: {os.path.basename(file_path)} ... ", Colors.BOLD, end="")
        
        sha256_hash = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            
            file_hash = sha256_hash.hexdigest()
            self.log("DONE", Colors.GREEN, end="\n")
            self.log(f"    SHA256: {file_hash}", Colors.CYAN)
            return file_hash

        except FileNotFoundError:
            self.log("FAILED", Colors.FAIL, end="\n")
            self.log(f"[!] Error: File {file_path} not found.", Colors.FAIL)
            return None

    def log_evidence(self, file_path, original_hash):
        """Logs the evidence acquisition to a text file."""
        log_path = os.path.join(self.log_folder, "chain_of_custody_log.txt")
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] ACQUIRED: {file_path} | HASH: {original_hash}\n"
        
        with open(log_path, "a") as log:
            log.write(log_entry)
        self.log(f"    Evidence Logged: {log_path}\n", Colors.BOLD)

    def calculate_entropy(self, data):
        """Calculates Shannon Entropy of a data block."""
        if not data:
            return 0
        entropy = 0
        length = len(data)
        counts = Counter(data)
        
        for count in counts.values():
            p_x = count / length
            if p_x > 0:
                entropy += - p_x * math.log2(p_x)
        return entropy

    def validate_structure(self, data_chunk):
        """Uses 'filetype' library to validate internal structure if available."""
        if filetype:
            kind = filetype.guess(data_chunk)
            if kind:
                return kind.mime
        return "Unknown"

    def scan_and_carve(self, file_path):
        """Scans the file for signatures, orphaned footers, and high entropy regions."""
        self.log("[*] Phase 2: Scanning & Carving", Colors.BLUE)
        self.log(f"    Target: {file_path}")
        
        try:
            with open(file_path, "rb") as f:
                content = f.read()
        except Exception as e:
            self.log(f"[!] Error reading file: {e}", Colors.FAIL)
            return

        found_files = []
        occupied_ranges = [] # Track (start, end) of carved files

        # Table Header
        self.log("-" * 90)
        self.log(f"{'OFFSET':<10} | {'TYPE':<15} | {'METHOD':<20} | {'STATUS/ALERT'}")
        self.log("-" * 90)

        # --- Pass 1: Standard Header-Based Carving ---
        for type_name, sig_info in self.signatures.items():
            header = sig_info['header']
            footer = sig_info.get('footer')
            
            # Using re.escape for safety, though for byte headers usually simple match works
            start_offsets = [m.start() for m in re.finditer(re.escape(header), content)]
            
            for start in start_offsets:
                end = -1
                
                if type_name == 'RTF':
                    # RTF False Positive Check: RTF should be mostly ASCII/Text at the start.
                    try:
                        # Grab a small sample after the header
                        sample = content[start:start+50]
                        # If meaningful high-entropy or binary junk is immediately after header, it's false.
                        # Real RTF usually looks like: {\rtf1\ansi\ansicpg1252...
                        # Check if it looks 'text-like'. 
                        # A simple heuristic: invalid ASCII control chars (besides \r\n\t) are suspicious for headers.
                        if b'\x00' in sample: 
                            # RTF shouldn't have null bytes in the header usually.
                            continue 
                    except:
                        pass

                # --- SPECIAL LOGIC FOR BMP (False Positive Reduction) ---
                if type_name == 'BMP':
                    # BMP Header: 'BM' (2 bytes) + Size (4 bytes) + Reserved (4 bytes) + Offset (4 bytes)
                    # Reserved bytes (offset 6-10) are usually 00 00 00 00.
                    if start + 10 <= len(content):
                        reserved = content[start+6 : start+10]
                        if reserved != b'\x00\x00\x00\x00':
                            continue # Likely random 'BM' bytes, not a real BMP
                        
                        # Also we can read size
                        try:
                            bmp_size = int.from_bytes(content[start+2:start+6], 'little')
                            if bmp_size > 0 and start + bmp_size <= len(content):
                                end = start + bmp_size
                        except:
                            pass


                # --- SPECIAL LOGIC FOR WAV / AVI (RIFF) ---
                if type_name in ['WAV', 'AVI']:
                    try:
                        # RIFF Header: 4 bytes "RIFF", 4 bytes Size (Little Endian), 4 bytes Type ("WAVE" or "AVI ")
                        if start + 8 <= len(content):
                            # Size is the size of the rest of the file *after* these 8 bytes usually, 
                            # or sometimes size includes everything after the size field (so +8 total to get file size)
                            # Standard RIFF: Bytes 4-7 = size of data following the size field.
                            # So Total File Size = SizeField + 8.
                            size_bytes = content[start+4 : start+8]
                            riff_payload_size = int.from_bytes(size_bytes, byteorder='little')
                            end = start + riff_payload_size + 8
                            
                            if end > len(content):
                                # Truncated or invalid
                                end = min(start + 10240, len(content))
                    except:
                        end = -1
                
                # --- STANDARD FOOTER LOGIC ---
                elif footer:
                    footer_search = content[start:]
                    footer_match = re.search(re.escape(footer), footer_search)
                    if footer_match:
                        end = start + footer_match.end()
                
                # --- FALLBACK ---
                if end == -1:
                    # Default carve size for header-only detections
                    end = min(start + 20480, len(content)) # 20KB sample

                extracted_data = content[start:end]
                
                is_overlap = any(extract_start < end and extract_end > start for extract_start, extract_end in occupied_ranges)
                if is_overlap:
                    continue 

                occupied_ranges.append((start, end))

                filename = f"carved_{start}_{type_name}.{sig_info['ext']}"
                output_path = os.path.join(self.output_folder, filename)
                
                with open(output_path, "wb") as out:
                    out.write(extracted_data)
                
                entropy = self.calculate_entropy(extracted_data)
                
                found_files.append({
                    'Offset': start,
                    'Size': len(extracted_data),
                    'File Type': type_name,
                    'Detection Method': 'Header Match',
                    'Entropy': round(entropy, 2),
                    'Alert': 'None',
                    'File Name': filename
                })
                self.log(f"{start:<10} | {type_name:<15} | Header Match         | Carved Successfully ({len(extracted_data)} bytes)", Colors.GREEN)

        # --- Pass 2: Orphaned Footer Detection ---
        for type_name, sig_info in self.signatures.items():
            footer = sig_info.get('footer')
            if not footer: continue

            footer_offsets = [m.end() for m in re.finditer(re.escape(footer), content)]

            for f_end in footer_offsets:
                covered = False
                for (o_start, o_end) in occupied_ranges:
                    if o_start < f_end <= o_end:
                        covered = True
                        break
                
                if not covered:
                    guess_start = max(0, f_end - 5000)
                    extracted_data = content[guess_start:f_end]
                    entropy = self.calculate_entropy(extracted_data)
                    
                    filename = f"suspect_orphan_{f_end}_{type_name}.{sig_info['ext']}"
                    output_path = os.path.join(self.output_folder, filename)
                    with open(output_path, "wb") as out:
                        out.write(extracted_data)

                    alert_msg = f"Orphaned {type_name} Footer found"
                    found_files.append({
                        'Offset': f_end, 
                        'Size': len(extracted_data),
                        'File Type': f"{type_name} (Partial)",
                        'Detection Method': 'Footer Only',
                        'Entropy': round(entropy, 2),
                        'Alert': alert_msg,
                        'File Name': filename
                    })
                    self.log(f"{f_end:<10} | {type_name + ' (End)':<15} | Footer Only          | ALERT: {alert_msg}", Colors.WARNING)

        # --- Pass 3: High Entropy Gap Analysis ---
        occupied_ranges.sort()
        current_pos = 0
        gaps = []
        for (start, end) in occupied_ranges:
            if start > current_pos:
                gaps.append((current_pos, start))
            current_pos = max(current_pos, end)
        if current_pos < len(content):
            gaps.append((current_pos, len(content)))

        for (g_start, g_end) in gaps:
            gap_size = g_end - g_start
            if gap_size > 512:
                chunk = content[g_start:g_end]
                entropy = self.calculate_entropy(chunk)
                
                if entropy > 7.5:
                    mime_guess = self.validate_structure(chunk[:2048])
                    
                    filename = f"hidden_blob_{g_start}.bin"
                    output_path = os.path.join(self.output_folder, filename)
                    with open(output_path, "wb") as out:
                        out.write(chunk)
                        
                    alert_msg = f"High Entropy ({round(entropy,2)}) Regions"
                    found_files.append({
                        'Offset': g_start,
                        'Size': gap_size,
                        'File Type': f"Unknown Blob",
                        'Detection Method': 'Entropy Analysis',
                        'Entropy': round(entropy, 2),
                        'Alert': alert_msg,
                        'File Name': filename
                    })
                    self.log(f"{g_start:<10} | {'Unknown Blob':<15} | Entropy Analysis     | ALERT: {alert_msg} (Possible Encryption)", Colors.FAIL)

        self.log("-" * 90)
        self.results = found_files
        self.log(f"    Total Artifacts Carved: {len(found_files)}\n", Colors.BOLD)
        return found_files

    def generate_report(self):
        """Generates a CSV report using Pandas."""
        self.log("[*] Phase 3: Reporting & Visualization", Colors.BLUE)
        if not self.results:
            self.log("    [!] No files carved. Skipping report.")
            return

        df = pd.DataFrame(self.results)
        cols = ['Offset', 'File Type', 'Detection Method', 'Alert', 'Entropy', 'Size', 'File Name']
        cols = [c for c in cols if c in df.columns]
        df = df[cols]
        
        report_path = os.path.join(self.output_folder, "carve_report.csv")
        df.to_csv(report_path, index=False)
        self.log(f"    [+] CSV Report: {report_path}", Colors.GREEN)
        return df

    def visualize_report(self, df):
        """Generates a pie chart of file types found using Matplotlib."""
        if df is None or df.empty:
            return

        try:
            type_counts = df['Detection Method'].value_counts()
            
            plt.figure(figsize=(10, 6))
            plt.subplot(1, 2, 1)
            df['File Type'].value_counts().plot(kind='pie', autopct='%1.1f%%', startangle=140)
            plt.title('File Types Recovered')
            plt.ylabel('')
            
            plt.subplot(1, 2, 2)
            type_counts.plot(kind='bar', color='orange')
            plt.title('Detection Methods')
            plt.xlabel('Method')
            plt.ylabel('Count')
            
            plt.tight_layout()
            chart_path = os.path.join(self.output_folder, "recovery_chart.png")
            plt.savefig(chart_path)
            self.log(f"    [+] Visual Chart: {chart_path}\n", Colors.GREEN)
        except Exception as e:
            self.log(f"    [!] Visualization Error: {e}\n", Colors.WARNING)

    def run(self, file_path):
        self.print_banner()
        
        # Step 1: Chain of Custody
        file_hash = self.calculate_hash(file_path)
        if not file_hash:
            return
        self.log_evidence(file_path, file_hash)
        
        # Step 2: Scan and Carve
        self.scan_and_carve(file_path)
        
        # Step 3: Reporting
        df = self.generate_report()
        
        # Step 4: Visualization
        self.visualize_report(df)

        self.log("=== SUMMARY OF OPERATIONS ===", Colors.HEADER)
        self.log(f"1. Evidence Hashed & Logged: {self.log_folder}\\chain_of_custody_log.txt", Colors.BOLD)
        self.log(f"2. Valid Files Extracted:  {len([f for f in self.results if 'Alert' in f and f['Alert'] == 'None'])}", Colors.BOLD)
        self.log(f"3. Anomalies Detected:     {len([f for f in self.results if 'Alert' in f and f['Alert'] != 'None'])}", Colors.BOLD)
        self.log(f"4. Output Directory:     {self.output_folder}", Colors.BOLD)
        self.log("Process completed successfully.", Colors.CYAN)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"{Colors.FAIL}Error: No input file specified.{Colors.ENDC}")
        print(f"Usage: python PyHEXCarve.py <path_to_evidence_file>")
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        tool = PyHEXCarve(output_folder=os.path.join(base_dir, "Carved_Output"), 
                            log_folder=os.path.join(base_dir, "Logs"))
        tool.run(sys.argv[1])
