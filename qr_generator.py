import qrcode
import socket
import os
from PIL import Image

def get_local_ip():
    """Get current machine's local IP address automatically"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

def generate_qr(port=5000):
    """Generate QR code for current IP and save to static folder"""
    ip  = get_local_ip()
    url = f"http://{ip}:{port}"

    print(f"\n{'='*50}")
    print(f"📱 App URL: {url}")
    print(f"{'='*50}")

    # Make sure static folder exists
    os.makedirs("static", exist_ok=True)

    # Generate QR
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)

    # Dark theme QR — red on dark
    img = qr.make_image(
        fill_color="#e94560",
        back_color="#0a0a14"
    )

    # Save
    path = "static/qr_code.png"
    img.save(path)
    print(f"✅ QR code saved: {path}")
    print(f"{'='*50}\n")

    return ip, url

if __name__ == "__main__":
    generate_qr()