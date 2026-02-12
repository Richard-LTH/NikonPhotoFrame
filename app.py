import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from main import build_frame, load_image, read_exif


class NikonPhotoFrameApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Nikon Photo Frame")
        self.geometry("980x680")
        self.minsize(900, 620)

        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.margin_ratio = tk.DoubleVar(value=0.08)

        self._preview_image = None
        self._preview_output = None

        self._build_ui()

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=12)
        root.pack(fill=tk.BOTH, expand=True)

        control = ttk.LabelFrame(root, text="输入与参数", padding=12)
        control.pack(fill=tk.X)

        file_row = ttk.Frame(control)
        file_row.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(file_row, text="输入图片").pack(side=tk.LEFT)
        ttk.Entry(file_row, textvariable=self.input_path, width=60).pack(
            side=tk.LEFT, padx=8, fill=tk.X, expand=True
        )
        ttk.Button(file_row, text="选择...", command=self._pick_input).pack(side=tk.LEFT)

        out_row = ttk.Frame(control)
        out_row.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(out_row, text="输出路径").pack(side=tk.LEFT)
        ttk.Entry(out_row, textvariable=self.output_path, width=60).pack(
            side=tk.LEFT, padx=8, fill=tk.X, expand=True
        )
        ttk.Button(out_row, text="保存为...", command=self._pick_output).pack(
            side=tk.LEFT
        )

        param_row = ttk.Frame(control)
        param_row.pack(fill=tk.X)
        ttk.Label(param_row, text="相框边距").pack(side=tk.LEFT)
        ttk.Scale(
            param_row,
            from_=0.03,
            to=0.18,
            variable=self.margin_ratio,
            orient=tk.HORIZONTAL,
        ).pack(side=tk.LEFT, padx=8, fill=tk.X, expand=True)
        ttk.Label(param_row, textvariable=self.margin_ratio, width=5).pack(side=tk.LEFT)

        action_row = ttk.Frame(control)
        action_row.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(action_row, text="生成相框", command=self._generate).pack(
            side=tk.RIGHT
        )

        preview = ttk.LabelFrame(root, text="预览", padding=12)
        preview.pack(fill=tk.BOTH, expand=True, pady=(12, 0))

        self.preview_label = ttk.Label(preview, text="请选择图片后生成预览")
        self.preview_label.pack(fill=tk.BOTH, expand=True)

    def _pick_input(self) -> None:
        filetypes = [
            ("Images", "*.jpg *.jpeg *.png *.tif *.tiff *.nef *.cr2 *.cr3 *.arw *.dng *.rw2 *.orf *.raf"),
            ("All files", "*.*"),
        ]
        path = filedialog.askopenfilename(title="选择图片", filetypes=filetypes)
        if path:
            self.input_path.set(path)
            if not self.output_path.get():
                base, _ = os.path.splitext(path)
                self.output_path.set(f"{base}_framed.jpg")

    def _pick_output(self) -> None:
        path = filedialog.asksaveasfilename(
            title="保存输出",
            defaultextension=".jpg",
            filetypes=[("JPEG", "*.jpg"), ("PNG", "*.png"), ("All files", "*.*")],
        )
        if path:
            self.output_path.set(path)

    def _generate(self) -> None:
        path = self.input_path.get().strip()
        if not path:
            messagebox.showwarning("提示", "请先选择图片")
            return

        thread = threading.Thread(target=self._generate_worker, daemon=True)
        thread.start()

    def _generate_worker(self) -> None:
        try:
            img = load_image(self.input_path.get())
            info = read_exif(self.input_path.get())
            framed = build_frame(
                img,
                info,
                margin_ratio=float(self.margin_ratio.get()),
            )
            self._show_preview(framed)

            out = self.output_path.get().strip()
            if not out:
                base, _ = os.path.splitext(self.input_path.get())
                out = f"{base}_framed.jpg"
                self.output_path.set(out)
            framed.save(out, quality=95)
        except Exception as exc:
            self._show_error(str(exc))

    def _show_preview(self, img: Image.Image) -> None:
        def _update():
            preview = img.copy()
            preview.thumbnail((860, 520))
            self._preview_output = ImageTk.PhotoImage(preview)
            self.preview_label.configure(image=self._preview_output, text="")

        self.after(0, _update)

    def _show_error(self, msg: str) -> None:
        self.after(0, lambda: messagebox.showerror("错误", msg))


if __name__ == "__main__":
    app = NikonPhotoFrameApp()
    app.mainloop()
