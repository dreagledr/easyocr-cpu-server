FROM python:3.10-slim

# Устанавливаем системные зависимости
RUN apt-get update && apt-get install -y \
    git \
    g++ \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Устанавливаем CPU-версию PyTorch и torchaudio
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

# Устанавливаем numpy < 2
RUN pip install --no-cache-dir 'numpy<2'

# Устанавливаем easyocr напрямую из PyPI
RUN pip install --no-cache-dir easyocr

WORKDIR /app

COPY ocr_server.py /app/

RUN pip install --no-cache-dir flask pillow

RUN mkdir -p /root/.EasyOCR/model

RUN python -c "import easyocr; reader = easyocr.Reader(['en'], gpu=False); print('Pre-downloading EN models for CPU inside image.')"

CMD ["python", "ocr_server.py"]
