import customtkinter as ctk
import os
import threading
import pandas as pd
from tkinter import filedialog
from PIL import Image
from PyHEXCarve import PyHEXCarve

# --- Aesthetic Config: RETRO POP / 90s OS ---
# Reference Vibe: Cute, Pastel, Thick Lines, Mac OS 9
BG_COLOR = "#7FB5CE"       # Retro Sky Blue
WINDOW_BG = "#FFF8E7"      # Creamy White (Paper)
TITLE_BAR_BG = "#FF8E72"   # Salmon/Coral
BTN_COLOR = "#FFD93D"      # Pop Yellow
BTN_HOVER = "#FFC107"      # Darker Yellow
TEXT_COLOR = "#000000"     # Stark Black
BORDER_COLOR = "#000000"   # Cartoon Outline

# Fonts
OS_FONT = ("Verdana", 12, "bold")
TITLE_FONT = ("Verdana", 14, "bold")
CONSOLE_FONT = ("Courier New", 12) 
REPORT_FONT = ("Courier New", 12) # Monospaced for perfect table alignment

ctk.set_appearance_mode("Light") # Switch to light mode for pastels to pop
ctk.set_default_color_theme("blue") 

class PyHEXCarveGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Window Config ---
        self.title("PyCarve OS 98")
        self.geometry("1200x800")
        self.configure(fg_color=BG_COLOR) # Retro Blue Desktop
        
        # Grid Layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- Sidebar (The "Toolbox") ---
        # Floating appearance with drop shadow effect (achieved via margin)
        self.sidebar_frame = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color=WINDOW_BG, 
                                          border_width=3, border_color=BORDER_COLOR)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)
        self.sidebar_frame.grid_rowconfigure(5, weight=1)

        # "Title Bar" for Sidebar
        self.sidebar_header = ctk.CTkLabel(self.sidebar_frame, text="::: TOOLBOX :::", 
                                           font=TITLE_FONT, fg_color=TITLE_BAR_BG, 
                                           text_color="white", height=35, corner_radius=0)
        self.sidebar_header.grid(row=0, column=0, sticky="ew", padx=3, pady=3)

        # Logo Icon replacement (Text Art)
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="💾 PyCarve", 
                                       font=("Verdana", 24, "bold"), text_color=TEXT_COLOR)
        self.logo_label.grid(row=1, column=0, padx=10, pady=(20, 20))

        # --- Retro Buttons ---
        self.btn_select_file = self.create_retro_button("📂 Open File", self.select_file)
        self.btn_select_file.grid(row=2, column=0, padx=15, pady=10, sticky="ew")
        
        self.btn_open_folder = self.create_retro_button("📁 Results Dir", self.open_output_folder)
        self.btn_open_folder.grid(row=3, column=0, padx=15, pady=10, sticky="ew")

        # Divider
        self.sep = ctk.CTkFrame(self.sidebar_frame, height=3, fg_color=BORDER_COLOR)
        self.sep.grid(row=4, column=0, padx=15, pady=20, sticky="ew")

        # Start Button (Pink/Red Pop)
        self.btn_start = ctk.CTkButton(self.sidebar_frame, text="▶ START", command=self.start_carving, 
                                       font=TITLE_FONT, fg_color="#FF6B6B", border_width=3, border_color=BORDER_COLOR, 
                                       text_color="white", hover_color="#EE5253", corner_radius=0, height=45)
        self.btn_start.grid(row=5, column=0, padx=15, pady=10, sticky="ew")

        # --- Main Area (The "Application Window") ---
        self.main_container = ctk.CTkFrame(self, corner_radius=0, fg_color=WINDOW_BG, 
                                            border_width=3, border_color=BORDER_COLOR)
        self.main_container.grid(row=0, column=1, sticky="nsew", padx=(0, 15), pady=15)
        self.main_container.grid_rowconfigure(2, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        # Main Window Title Bar
        self.main_header = ctk.CTkFrame(self.main_container, height=35, fg_color="#F4C095", corner_radius=0,
                                        border_width=0)
        self.main_header.grid(row=0, column=0, sticky="ew", padx=3, pady=3)
        
        # Window Controls (Fake)
        self.win_title = ctk.CTkLabel(self.main_header, text="  Search Results", font=TITLE_FONT, text_color=TEXT_COLOR)
        self.win_title.pack(side="left")
        self.win_xx = ctk.CTkLabel(self.main_header, text="[X]  ", font=TITLE_FONT, text_color=TEXT_COLOR)
        self.win_xx.pack(side="right")

        # Status Bar (Address Bar style)
        self.status_frame = ctk.CTkFrame(self.main_container, fg_color="white", corner_radius=0, 
                                         border_width=3, border_color=BORDER_COLOR, height=40)
        self.status_frame.grid(row=1, column=0, sticky="ew", padx=15, pady=10)
        self.status_frame.pack_propagate(False) # Force height to stay fixed
        
        # Label "Address:"
        self.addr_lbl = ctk.CTkLabel(self.status_frame, text=" 🌐 Address: ", font=OS_FONT, text_color=TEXT_COLOR)
        self.addr_lbl.pack(side="left", padx=(5, 0), pady=0)
        
        # Address Value (The File Path)
        self.file_label = ctk.CTkEntry(self.status_frame, font=OS_FONT, text_color="#333333", 
                                       fg_color="white", border_width=0, corner_radius=0)
        self.file_label.pack(side="left", fill="x", expand=True, padx=5, pady=5)
        self.file_label.insert(0, "C:\\Forensics\\Select_Target...")
        self.file_label.configure(state="readonly")
        
        # "Go" Button (Decorative)
        self.go_btn = ctk.CTkButton(self.status_frame, text="GO", width=40, height=25, 
                                    font=("Verdana", 10, "bold"), fg_color=BTN_COLOR, 
                                    text_color=TEXT_COLOR, hover_color=BTN_HOVER, 
                                    corner_radius=0, border_width=2, border_color="black")
        self.go_btn.pack(side="right", padx=5, pady=5)

        # Tabview (Folder Tabs)
        self.tabview = ctk.CTkTabview(self.main_container, width=600, height=400, fg_color=WINDOW_BG, 
                                      text_color=TEXT_COLOR, segmented_button_fg_color="white",
                                      segmented_button_selected_color=BTN_COLOR, segmented_button_selected_hover_color=BTN_HOVER,
                                      segmented_button_unselected_color="#DDDDDD", segmented_button_unselected_hover_color="#EEEEEE",
                                      corner_radius=0, border_width=3, border_color=BORDER_COLOR)
        self.tabview.grid(row=2, column=0, sticky="nsew", padx=15, pady=(0, 15))
        
        self.tabview.add("Activity Log")
        self.tabview.add("Case Report")
        self.tabview.add("Visuals")

        # Tab 1: Console (Notepad Style)
        self.console_box = ctk.CTkTextbox(self.tabview.tab("Activity Log"), width=600, height=400, 
                                          font=CONSOLE_FONT, fg_color="white", text_color="black", 
                                          corner_radius=0, border_width=2, border_color="#CCCCCC")
        self.console_box.pack(fill="both", expand=True, padx=5, pady=5)

        # Tab 2: Formal Report (Document Style)
        self.report_box = ctk.CTkTextbox(self.tabview.tab("Case Report"), width=600, height=400,
                                         font=REPORT_FONT, fg_color="white", text_color="black",
                                         corner_radius=0, border_width=0, border_spacing=20)
        self.report_box.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Tab 3: Chart Area
        self.chart_label = ctk.CTkLabel(self.tabview.tab("Visuals"), text="Waiting for data...", 
                                        font=OS_FONT, text_color=TEXT_COLOR)
        self.chart_label.pack(fill="both", expand=True)

        # --- Internal State ---
        self.selected_file_path = None
        self.output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Carved_Output")
        self.log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Logs")

    def create_retro_button(self, text, command):
        """Helper to create consistent Retro buttons"""
        return ctk.CTkButton(self.sidebar_frame, text=text, command=command, 
                             font=OS_FONT, fg_color=BTN_COLOR, 
                             border_width=3, border_color=BORDER_COLOR, text_color=TEXT_COLOR,
                             hover_color=BTN_HOVER, corner_radius=0, height=40)

    def select_file(self):
        filename = filedialog.askopenfilename(title="Open File...", filetypes=[("All Files", "*.*"), ("Raw Files", "*.raw")])
        if filename:
            self.selected_file_path = filename
            
            # Update Address Bar
            self.file_label.configure(state="normal")
            self.file_label.delete(0, "end")
            self.file_label.insert(0, filename)
            self.file_label.configure(state="readonly")
            
            self.console_log(f"Loading file: {filename}...")

    def open_output_folder(self):
        if os.path.exists(self.output_dir):
            os.startfile(self.output_dir)
        else:
            self.console_log("Error: Folder not found.")

    def console_log(self, message):
        """Callback to print text to the GUI console."""
        self.console_box.insert("end", message + "\n")
        self.console_box.see("end") 

    def start_carving(self):
        if not self.selected_file_path:
            self.console_log("Error: Please select a file first.")
            return
        
        self.btn_start.configure(state="disabled", text="Working...")
        self.console_box.delete("1.0", "end") 
        self.report_box.delete("1.0", "end")
        self.report_box.insert("1.0", "\n\n      Generating Report...\n")
        
        threading.Thread(target=self.run_tool_logic, daemon=True).start()

    def run_tool_logic(self):
        try:
            tool = PyHEXCarve(output_folder=self.output_dir, log_folder=self.log_dir, log_callback=self.console_log)
            tool.run(self.selected_file_path)
            
            # Post-Processing: Update UI
            self.display_chart()
            self.generate_formal_report()
            
        except Exception as e:
            self.console_log(f"Error: {str(e)}")
        finally:
            self.btn_start.configure(state="normal", text="▶ START")

    def display_chart(self):
        """Loads and displays the generated pie chart."""
        chart_path = os.path.join(self.output_dir, "recovery_chart.png")
        if os.path.exists(chart_path):
            try:
                original_img = Image.open(chart_path)
                # Stretched visuals for better visibility
                ctk_img = ctk.CTkImage(light_image=original_img, dark_image=original_img, size=(900, 600))
                self.chart_label.configure(image=ctk_img, text="")
            except Exception as e:
                self.console_log(f"Load Error: {e}")

    def generate_formal_report(self):
        """Reads the CSV and creates a pretty text report for the Case Report tab."""
        csv_path = os.path.join(self.output_dir, "carve_report.csv")
        
        # Header
        report_text =  "############################################################\n"
        report_text += "              FORENSIC EXAMINATION REPORT                   \n"
        report_text += "############################################################\n\n"
        
        report_text += f"CASE REF:    {os.path.basename(self.selected_file_path) if self.selected_file_path else 'N/A'}\n"
        report_text += f"DATE:        {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        report_text += f"EXAMINER:    PyHEXCarve Automated Tool\n"
        report_text += f"STATUS:      [COMPLETED]\n\n"
        
        report_text += "============================================================\n"
        report_text += " I. EXECUTIVE SUMMARY \n"
        report_text += "============================================================\n"
        
        if os.path.exists(csv_path):
            try:
                df = pd.read_csv(csv_path)
                
                # Stats
                total_files = len(df)
                jpgs = len(df[df['File Type'] == 'JPEG'])
                pngs = len(df[df['File Type'] == 'PNG'])
                anomalies = len(df[df['Alert'] != 'None'])
                
                report_text += f"\nTotal Artifacts Recovered : {total_files}\n"
                report_text += f"  > JPEG Images           : {jpgs}\n"
                report_text += f"  > PNG Images            : {pngs}\n"
                report_text += f"  > PDFs / Documents      : {len(df[df['File Type'] == 'PDF'])}\n"
                report_text += f"  > Anomalies Detected    : {anomalies} (!)\n\n"
                
                report_text += "============================================================\n"
                report_text += " II. ARTIFACTS TABLE \n"
                report_text += "============================================================\n\n"
                
                # Table Header
                # Using fixed spacing because Font is now Monospaced
                header_fmt = "{:<8} | {:<20} | {:<12} | {:<25}\n"
                row_fmt    = "{:<8} | {:<20} | {:<12} | {:<25}\n"
                
                report_text += header_fmt.format("OFFSET", "FILE TYPE", "SIZE (B)", "STATUS/ALERT")
                report_text += "-"*75 + "\n"
                
                for index, row in df.iterrows():
                    # Truncate strings if too long
                    ftype = (row['File Type'][:19] + '..') if len(row['File Type']) > 19 else row['File Type']
                    alert = row['Alert'] if pd.notna(row['Alert']) and row['Alert'] != 'None' else "OK"
                    
                    report_text += row_fmt.format(str(row['Offset']), ftype, str(row['Size']), alert)
                
                report_text += "-"*75 + "\n"
                report_text += "\n[END OF REPORT] - GENERATED BY PYHEXCARVE"
                
            except Exception as e:
                report_text += f"\n[ERROR] Could not parse report data: {e}"
        else:
            report_text += "\n[No Data Found] - Has the carving process finished?"
            
        # Update UI
        self.report_box.delete("1.0", "end")
        self.report_box.insert("1.0", report_text)
        self.console_log("Report Table Formatted.")

if __name__ == "__main__":
    app = PyHEXCarveGUI()
    app.mainloop()
