"""Generate placeholder overlay/QR assets (no real payment data)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parents[1]
pay = BASE / "assets" / "payment"
ov = BASE / "assets" / "overlays"
pay.mkdir(parents=True, exist_ok=True)
ov.mkdir(parents=True, exist_ok=True)


def font(size):
    for name in ("segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            continue
    return ImageFont.load_default()


# Placeholder QR (clearly marked, NOT a real payment code)
qr = Image.new("RGB", (240, 240), "white")
d = ImageDraw.Draw(qr)
d.rectangle([10, 10, 230, 230], outline="black", width=4)
d.text((40, 90), "PLACEHOLDER", fill="black", font=font(20))
d.text((55, 120), "UPI QR", fill="black", font=font(20))
d.text((40, 150), "NOT VALID", fill="red", font=font(16))
qr.save(pay / "upi_qr_placeholder.png")

# 720p overlay preview with safe zones marked
ovl = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
d = ImageDraw.Draw(ovl)
# donation panel bottom-right
d.rectangle([980, 470, 1260, 700], fill=(15, 20, 25, 200), outline=(94, 129, 172, 255), width=2)
d.text((1000, 485), "Support the stream", fill=(230, 237, 243, 255), font=font(18))
qr2 = qr.resize((150, 150)).convert("RGBA")
ovl.paste(qr2, (1030, 520))
d.text((1000, 680), "@your_telegram_placeholder", fill=(139, 152, 165, 255), font=font(14))
# channel name top-left
d.rectangle([20, 20, 360, 70], fill=(15, 20, 25, 160))
d.text((36, 32), "Genshin Live", fill=(230, 237, 243, 255), font=font(22))
ovl.save(ov / "overlay_720p_preview.png")

print("Placeholder assets written.")
print(" -", pay / "upi_qr_placeholder.png")
print(" -", ov / "overlay_720p_preview.png")