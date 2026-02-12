import os
from PIL import Image
from main import build_frame, ExifInfo

def test_generate_frame():
    # Create a dummy image
    img = Image.new("RGB", (3000, 2000), (100, 150, 200))
    
    # Create dummy EXIF info
    info = ExifInfo(
        iso="100",
        aperture="f/2.8",
        lens="NIKKOR Z 24-70mm f/2.8 S",
        focal="50mm",
        shutter="1/200s",
        model="NIKON Z 6",
    )
    
    # Generate frame
    try:
        framed = build_frame(img, info, margin_ratio=0.08)
        framed.save("test_output_framed.jpg", quality=95)
        print("Success: test_output_framed.jpg created")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_generate_frame()
