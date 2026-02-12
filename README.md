# Nikon Photo Frame

读取 RAW/JPG 的 EXIF 信息，并生成白色拍立得风格相框与参数标注的成片。提供简单 UI 应用。

## 安装

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 使用

```bash
python app.py
```

CLI 模式仍可用：

```bash
python main.py /path/to/image.jpg
python main.py /path/to/image.nef -o /path/to/output.jpg
```

## 说明

- 支持常见 RAW：NEF/CR2/CR3/ARW/DNG/RW2/ORF/RAF
- 读取 ISO、光圈、镜头、焦段、快门、机身信息
- 输出默认生成 `<input>_framed.jpg`