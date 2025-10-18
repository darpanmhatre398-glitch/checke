import os
import re
import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox

# --- Helper Function (No change) ---
def get_dmc_name(adoc_file_path):
    """
    Extracts the 'DMC Name' (the base name without extension) 
    from the ADOC file path.
    """
    base_name = os.path.basename(adoc_file_path)
    return os.path.splitext(base_name)[0]

# --- MODIFIED CORE CHECK FUNCTION (Ignoring Extensions in Folder) ---
def check_adoc_images(adoc_file_path, images_root_path, output_area, is_single_folder_mode):
    """
    Performs the core ICN verification logic, ignoring file extensions in the 
    physical image folder for matching.
    """
    
    # 1. Determine the paths based on mode
    dmc_name = get_dmc_name(adoc_file_path)
    
    if is_single_folder_mode:
        image_folder_path = images_root_path
        folder_description = " (SINGLE MASTER FOLDER MODE - Filename only matching)"
    else:
        image_folder_path = os.path.join(images_root_path, dmc_name)
        folder_description = f" (DMC SUBFOLDER MODE - looking for: /{dmc_name})"
    
    # --- Enhanced Header ---
    output_area.insert(tk.END, "\n" + "=" * 60 + "\n", 'header')
    output_area.insert(tk.END, f"  DMC: {dmc_name.upper()}\n", 'header')
    output_area.insert(tk.END, f"  Source ADOC: {os.path.basename(adoc_file_path)}\n", 'info')
    output_area.insert(tk.END, f"  Target Folder: {image_folder_path}{folder_description}\n", 'info')
    output_area.insert(tk.END, "=" * 60 + "\n", 'header')

    # 2. Define the Regex Pattern 
    ICN_ONLY_PATTERN = re.compile(
        r'icn:?:?(.+?)\[|icn=([^\s,\]]+)', 
        re.IGNORECASE
    )

    # 3. Extract Referenced ICNs from ADOC
    referenced_images = set()
    try:
        with open(adoc_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            matches = ICN_ONLY_PATTERN.findall(content)
            
            for match_tuple in matches:
                # Find the non-empty capture group
                if match_tuple[0]:
                    raw_match = match_tuple[0] # Target from icn:: macro
                elif match_tuple[1]:
                    raw_match = match_tuple[1] # Target from icn= attribute
                else:
                    continue 

                stripped_match = raw_match.strip()
                
                # CRITICAL FIX: Strip the extension from the reference if present, 
                # as we will also strip it from the existing files in Step 4.
                stripped_match = os.path.splitext(stripped_match)[0]

                # --- FIX FOR SINGLE FOLDER MODE (STEP 3) ---
                if is_single_folder_mode:
                    # Strip the path from the reference
                    stripped_match = os.path.basename(stripped_match)
                # ------------------------------------------
                    
                referenced_images.add(stripped_match)

    except FileNotFoundError:
        output_area.insert(tk.END, f"\n[FATAL ERROR] AsciiDoc file not found at {adoc_file_path}\n", 'error')
        return
    except Exception as e:
        output_area.insert(tk.END, f"\n[FATAL ERROR] Reading ADOC file: {e}\n", 'error')
        return


    # 4. List Existing Images in the Document's Specific Folder
    existing_images = set()
    folder_exists = os.path.isdir(image_folder_path)
    
    if not folder_exists:
        output_area.insert(tk.END, f"\n[FOLDER WARNING] Target ICN folder NOT found. Cannot perform UNUSED check.\n", 'warning')
    else:
        try:
            for root, _, files in os.walk(image_folder_path):
                for file in files:
                    if file.startswith('.'):
                        continue
                        
                    relative_path = os.path.join(root, file)
                    
                    # Calculate path relative to the root of the search (images_root_path)
                    relative_path = os.path.relpath(relative_path, images_root_path)
                    
                    # ✅ FIX APPLIED: Strip the file extension from the physical file name for comparison.
                    base_name_no_ext = os.path.splitext(relative_path)[0]
                    
                    # --- FIX FOR SINGLE FOLDER MODE (STEP 4) ---
                    if is_single_folder_mode:
                        # In single mode, we only use the filename, stripped of path and extension.
                        base_name_no_ext = os.path.basename(base_name_no_ext)
                    # ------------------------------------------

                    existing_images.add(base_name_no_ext.replace(os.path.sep, '/'))
        except Exception as e:
            output_area.insert(tk.END, f"\n[ERROR] Listing files in {image_folder_path}: {e}\n", 'error')
            return

    # 5. Perform Checks (Set Operations)

    # --- Check A: Missing ICNs (Referenced - Existing) ---
    missing_images = referenced_images - existing_images
    output_area.insert(tk.END, "\n" + "-" * 25 + " CHECK A: MISSING ICN FILES " + "-" * 25 + "\n", 'section')
    
    if missing_images:
        output_area.insert(tk.END, f"  STATUS: ❌ {len(missing_images)} MISSING ICN FILE(S) FOUND! (Reference exists, file does not)\n\n", 'error')
        # Display the base filename without the extension, since that is what was referenced
        for img in sorted(missing_images):
            output_area.insert(tk.END, f"    > {img}\n", 'error')
    else:
        output_area.insert(tk.END, "  STATUS: ✅ All referenced ICN files are present.\n", 'success')

    # --- Check B: Unused ICNs (Existing - Referenced) ---
    unused_images = existing_images - referenced_images
    output_area.insert(tk.END, "\n" + "-" * 25 + " CHECK B: UNUSED FILES " + "-" * 25 + "\n", 'section')
    
    if not folder_exists:
        output_area.insert(tk.END, "  STATUS: N/A (ICN folder not found)\n")
    else:
        if unused_images:
            output_area.insert(tk.END, f"  STATUS: ⚠️ {len(unused_images)} UNUSED FILE(S) FOUND. (File exists, no ICN reference in ADOC)\n", 'warning')
            output_area.insert(tk.END, "  Action: These files can potentially be deleted for cleanup.\n\n", 'warning_note')
            # Display the base filename without the extension
            for img in sorted(unused_images):
                output_area.insert(tk.END, f"    > {img}\n", 'warning')
        else:
            output_area.insert(tk.END, "  STATUS: ✅ No unreferenced files found in the target folder.\n", 'success')
        
    output_area.insert(tk.END, "\n" + "=" * 60 + "\n", 'header')
    output_area.see(tk.END)

# --- AdocImageCheckerApp Class (No change needed) ---
class AdocImageCheckerApp:
    def __init__(self, master):
        self.master = master
        master.title("ADOC Image/ICN Checker")
        master.geometry("800x650") 

        self.adoc_files = []
        self.images_root_path = ""
        
        # Variable for the checkbox state
        self.use_single_image_folder = tk.BooleanVar() 
        self.use_single_image_folder.set(False) # Default to DMC subfolder mode

        # --- Setup the UI Variables ---
        self.adoc_list_var = tk.StringVar(value="No ADOC files selected.")
        self.images_root_var = tk.StringVar(value="No Images Root folder selected.")

        # --- Setup the UI Layout ---
        self.setup_controls(master)
        self.setup_output(master)

        # Configure colors and fonts for the output area
        self.output_area.tag_config('error', foreground='#FF5555') 
        self.output_area.tag_config('warning', foreground='#FFC300')
        self.output_area.tag_config('warning_note', foreground='#AAAAAA', font=('Consolas', 9, 'italic'))
        self.output_area.tag_config('success', foreground='#55FF55') 
        self.output_area.tag_config('header', foreground='cyan', font=('Consolas', 11, 'bold'))
        self.output_area.tag_config('info', foreground='#FFFFFF', font=('Consolas', 10))
        self.output_area.tag_config('section', foreground='yellow', font=('Consolas', 10, 'bold'))

    def setup_controls(self, master):
        # Frame for controls
        control_frame = tk.Frame(master, padx=10, pady=10)
        control_frame.pack(fill='x')

        # 1. ADOC File Selection
        tk.Label(control_frame, text="1. Select ADOC Files:").grid(row=0, column=0, sticky='w', pady=5)
        tk.Button(control_frame, text="Browse ADOC Files", command=self.select_adoc_files).grid(row=0, column=1, sticky='w', padx=5)
        tk.Label(control_frame, textvariable=self.adoc_list_var, wraplength=400, justify='left').grid(row=0, column=2, sticky='w')

        # 2. Images Root Folder Selection
        tk.Label(control_frame, text="2. Select Images Folder:").grid(row=1, column=0, sticky='w', pady=5)
        tk.Button(control_frame, text="Browse Folder", command=self.select_images_root).grid(row=1, column=1, sticky='w', padx=5)
        tk.Label(control_frame, textvariable=self.images_root_var, wraplength=400, justify='left').grid(row=1, column=2, sticky='w')
        
        # 2.5 New Checkbox for Single Folder Mode
        tk.Checkbutton(
            control_frame, 
            text="Use single folder for ALL images/ICNs (Ignore DMC subfolders, match by filename)",
            variable=self.use_single_image_folder
        ).grid(row=2, column=0, columnspan=3, sticky='w', pady=5)


        # 3. Run Button
        tk.Button(control_frame, text="4. RUN CHECK", command=self.run_checks, font=('Arial', 12, 'bold'), bg='lightblue').grid(row=3, column=0, columnspan=3, pady=15, sticky='we')

        # Grid configuration for stretching
        control_frame.grid_columnconfigure(2, weight=1)

    def setup_output(self, master):
        # Frame for output
        output_frame = tk.LabelFrame(master, text="Results Output", padx=5, pady=5)
        output_frame.pack(fill='both', expand=True, padx=10, pady=5)

        self.output_area = scrolledtext.ScrolledText(output_frame, wrap=tk.WORD, height=20, width=80, bg='black', fg='white', font=('Consolas', 10))
        self.output_area.pack(fill='both', expand=True)
    
    def select_adoc_files(self):
        """Allows user to select multiple .adoc files."""
        files = filedialog.askopenfilenames(
            title="Select AsciiDoc (.adoc) Files",
            filetypes=[("AsciiDoc Files", "*.adoc"), ("All Files", "*.*")]
        )
        if files:
            self.adoc_files = list(files)
            self.adoc_list_var.set(f"{len(self.adoc_files)} files selected.")
        else:
            self.adoc_files = []
            self.adoc_list_var.set("No ADOC files selected.")

    def select_images_root(self):
        """Allows user to select the parent folder of all DMC image folders OR the single master folder."""
        folder = filedialog.askdirectory(title="Select the Images Root Folder (DMC Parent or Single Master Folder)")
        if folder:
            self.images_root_path = folder
            self.images_root_var.set(self.images_root_path)
        else:
            self.images_root_path = ""
            self.images_root_var.set("No Images Root folder selected.")
    
    def run_checks(self):
        """The main function to execute the checks on all selected files."""
        self.output_area.delete('1.0', tk.END) # Clear previous results

        if not self.adoc_files or not self.images_root_path:
            messagebox.showerror("Error", "Please complete steps 1 and 2.")
            return

        is_single_mode = self.use_single_image_folder.get()
        mode_text = "SINGLE MASTER FOLDER" if is_single_mode else "DMC SUBFOLDER"
        
        self.output_area.insert(tk.END, "Starting Image/ICN verification checks...\n", 'header')
        self.output_area.insert(tk.END, f"MODE: {mode_text}\n", 'header')
        self.output_area.insert(tk.END, f"Root Image Folder: {self.images_root_path}\n", 'info')
        self.output_area.insert(tk.END, "=" * 60 + "\n", 'header')

        for adoc_file in self.adoc_files:
            # Pass the new boolean argument to the check function
            check_adoc_images(adoc_file, self.images_root_path, self.output_area, is_single_mode)
            
        messagebox.showinfo("Complete", "Image/ICN verification checks completed!")

# --- Main execution block ---
if __name__ == "__main__":
    root = tk.Tk()
    app = AdocImageCheckerApp(root)
    root.mainloop()