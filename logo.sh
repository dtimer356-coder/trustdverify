# Buat logo dengan Python
python3 -c "
from PIL import Image, ImageDraw, ImageFont
img = Image.new('RGB', (200, 200), color='#0A0A0F')
draw = ImageDraw.Draw(img)

# Draw outer circle
draw.ellipse([40, 40, 160, 160], outline='#00FFFF', width=6)

# Draw inner circle
draw.ellipse([60, 60, 140, 140], fill='#9D4EDD')

# Draw TDV text
try:
    font = ImageFont.truetype('arial.ttf', 36)
except:
    # Create a simple font
    from PIL import ImageFont
    font = ImageFont.load_default()

draw.text((75, 82), 'TDV', fill='#FFFFFF', font=font)

# Add glow effect (multiple circles)
for i in range(3):
    offset = i * 3
    draw.ellipse([40-offset, 40-offset, 160+offset, 160+offset], 
                outline='#00FFFF', width=1)

img.save('static/logo.png')
print('✅ Logo created at static/logo.png')
"
