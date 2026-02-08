# 1. Install Flask dulu (pasti berhasil)
pip install Flask==2.3.3

# 2. Install packages yang ringan
pip install Werkzeug==2.3.7
pip install qrcode==7.4.2
pip install reportlab==4.0.4
pip install PyPDF2==3.0.1
pip install python-dotenv==1.0.0

# 3. Coba install Pillow versi lama
pip install Pillow==9.5.0 || echo "Pillow optional, continuing without it"

# 4. Run install script
python install.py

# 5. Run aplikasi
python app.py
