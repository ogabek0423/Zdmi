# AI Vision Pro

Rasm, video va kameradagi obyektlarni aniqlaydigan veb-ilova. Obyektlarni YOLOv8 modeli topadi, oynasi Streamlit'da yozilgan.

## Imkoniyatlar

- Rasm yoki video yuklab, undagi obyektlarni aniqlash
- Brauzer kamerasi orqali jonli aniqlash (WebRTC)
- Ishonch chegarasini (confidence) sozlash
- Topilgan obyektlarni turi bo'yicha sanash

## Ishga tushirish

```bash
git clone https://github.com/ogabek0423/Zdmi.git
cd Zdmi
python -m venv venv
venv\Scripts\activate        # Linux va macOS: source venv/bin/activate
pip install -r requirements.txt
streamlit run Home.py
```

`yolov8n.pt` modeli birinchi ishga tushirishda avtomatik yuklab olinadi.

## Tuzilma

| Fayl | Vazifasi |
|---|---|
| `Home.py` | Bosh sahifa |
| `pages/Obyektni_aniqlash.py` | Rasm, video va kamera bilan ishlash sahifasi |
| `models/` | Brauzersiz, alohida oynada ishlaydigan modullar |

**Texnologiyalar:** Python, Streamlit, Ultralytics YOLOv8, OpenCV, PyTorch
