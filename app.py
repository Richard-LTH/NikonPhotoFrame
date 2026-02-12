import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import List

from main import build_frame, load_image, read_exif

class NikonPhotoFrameApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Nikon Photo Frame - Batch Processor")
        self.geometry("600x500")
        self.minsize(500, 400)
        
        # Data
        self.file_list: List[str] = []
        self.output_dir = tk.StringVar()
        self.margin_ratio = tk.DoubleVar(value=0.08)
        self.is_processing = False
        
        self._setup_styles()
        self._build_ui()
        
    def _setup_styles(self) -> None:
        style = ttk.Style()
        style.theme_use('clam')  # Use a theme that supports more customization
        
        # Colors
        bg_color = "#f5f5f7"
        fg_color = "#333333"
        accent_color = "#007aff"
        
        self.configure(bg=bg_color)
        
        style.configure(
            "TFrame", 
            background=bg_color
        )
        style.configure(
            "TLabel", 
            background=bg_color, 
            foreground=fg_color, 
            font=("Helvetica", 12)
        )
        style.configure(
            "TButton", 
            font=("Helvetica", 12),
            padding=6
        )
        style.configure(
            "Accent.TButton", 
            foreground="white", 
            background=accent_color,
            font=("Helvetica", 12, "bold")
        )
        style.map(
            "Accent.TButton",
            background=[("active", "#0062cc"), ("disabled", "#cccccc")]
        )
        style.configure(
            "TLabelframe",
            background=bg_color,
            foreground=fg_color
        )
        style.configure(
            "TLabelframe.Label",
            background=bg_color,
            foreground=fg_color,
            font=("Helvetica", 11, "bold")
        )

    def _build_ui(self) -> None:
        main_container = ttk.Frame(self, padding=20)
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # --- Settings Section ---
        settings_frame = ttk.LabelFrame(main_container, text="设置", padding=15)
        settings_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Margin Slider
        margin_row = ttk.Frame(settings_frame)
        margin_row.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(margin_row, text="相框边距:").pack(side=tk.LEFT)
        ttk.Scale(
            margin_row, 
            from_=0.03, 
            to=0.18, 
            variable=self.margin_ratio, 
            orient=tk.HORIZONTAL
        ).pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        ttk.Label(margin_row, textvariable=self.margin_ratio, width=5).pack(side=tk.LEFT)

        # Output Directory
        out_row = ttk.Frame(settings_frame)
        out_row.pack(fill=tk.X, pady=(5, 0))
        ttk.Label(out_row, text="输出目录:").pack(side=tk.LEFT)
        self.entry_out = ttk.Entry(out_row, textvariable=self.output_dir)
        self.entry_out.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        ttk.Button(out_row, text="浏览...", command=self._pick_output_dir).pack(side=tk.LEFT)
        
        # --- File List Section ---
        list_frame = ttk.LabelFrame(main_container, text="待处理照片", padding=15)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # Toolbar
        toolbar = ttk.Frame(list_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        ttk.Button(toolbar, text="添加照片...", command=self._add_photos).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(toolbar, text="清空列表", command=self._clear_list).pack(side=tk.LEFT)
        self.lbl_count = ttk.Label(toolbar, text="0 张照片")
        self.lbl_count.pack(side=tk.RIGHT)
        
        # Listbox with scrollbar
        list_scroll = ttk.Frame(list_frame)
        list_scroll.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(list_scroll)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.listbox = tk.Listbox(
            list_scroll, 
            selectmode=tk.EXTENDED, 
            yscrollcommand=scrollbar.set,
            font=("Helvetica", 11),
            bg="white",
            bd=1,
            relief="solid",
            highlightthickness=0
        )
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.listbox.yview)
        
        # --- Action Section ---
        action_frame = ttk.Frame(main_container, padding=(0, 15, 0, 0))
        action_frame.pack(fill=tk.X)
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            action_frame, 
            variable=self.progress_var, 
            maximum=100
        )
        self.progress_bar.pack(fill=tk.X, pady=(0, 10))
        
        self.btn_process = ttk.Button(
            action_frame, 
            text="开始批量处理", 
            style="Accent.TButton", 
            command=self._start_processing
        )
        self.btn_process.pack(fill=tk.X, ipady=5)
        
        self.status_var = tk.StringVar(value="准备就绪")
        ttk.Label(action_frame, textvariable=self.status_var, font=("Helvetica", 10), foreground="#666").pack(pady=(5, 0))

    def _pick_output_dir(self) -> None:
        path = filedialog.askdirectory()
        if path:
            self.output_dir.set(path)
            
    def _add_photos(self) -> None:
        filetypes = [
            ("Images", "*.jpg *.jpeg *.png *.tif *.tiff *.nef *.cr2 *.cr3 *.arw *.dng *.rw2 *.orf *.raf"),
            ("All files", "*.*"),
        ]
        paths = filedialog.askopenfilenames(title="选择照片", filetypes=filetypes)
        if paths:
            for path in paths:
                if path not in self.file_list:
                    self.file_list.append(path)
                    self.listbox.insert(tk.END, os.path.basename(path))
            self._update_count()
            
    def _clear_list(self) -> None:
        self.file_list.clear()
        self.listbox.delete(0, tk.END)
        self._update_count()
        
    def _update_count(self) -> None:
        self.lbl_count.config(text=f"{len(self.file_list)} 张照片")

    def _start_processing(self) -> None:
        if not self.file_list:
            messagebox.showwarning("提示", "请先添加照片")
            return
            
        if self.is_processing:
            return
            
        self.is_processing = True
        self.btn_process.config(state=tk.DISABLED)
        self.progress_var.set(0)
        
        thread = threading.Thread(target=self._process_worker, daemon=True)
        thread.start()
        
    def _process_worker(self) -> None:
        total = len(self.file_list)
        success_count = 0
        output_dir = self.output_dir.get().strip()
        
        for i, path in enumerate(self.file_list):
            try:
                self.status_var.set(f"正在处理 ({i+1}/{total}): {os.path.basename(path)}...")
                
                # Determine output path
                if output_dir:
                    if not os.path.exists(output_dir):
                        os.makedirs(output_dir)
                    base = os.path.splitext(os.path.basename(path))[0]
                    out_path = os.path.join(output_dir, f"{base}_framed.jpg")
                else:
                    base, _ = os.path.splitext(path)
                    out_path = f"{base}_framed.jpg"
                
                # Process
                img = load_image(path)
                info = read_exif(path)
                framed = build_frame(
                    img,
                    info,
                    margin_ratio=float(self.margin_ratio.get()),
                )
                framed.save(out_path, quality=95)
                success_count += 1
                
            except Exception as e:
                print(f"Failed to process {path}: {e}")
            
            # Update progress
            progress = ((i + 1) / total) * 100
            self.progress_var.set(progress)
            
        self.status_var.set(f"完成！成功处理 {success_count} / {total} 张照片")
        self.after(0, self._processing_done)

    def _processing_done(self) -> None:
        self.is_processing = False
        self.btn_process.config(state=tk.NORMAL)
        messagebox.showinfo("完成", "批量处理已完成")

if __name__ == "__main__":
    app = NikonPhotoFrameApp()
    app.mainloop()
