from flask import Flask, request, jsonify
import easyocr
import io
import numpy as np
import cv2
import os

app = Flask(__name__)

# Загружаем модель один раз при старте сервера
reader = easyocr.Reader(['en'], gpu=False) # Укажите нужные языки

def convert_numpy_types(obj):
    """Рекурсивно преобразует numpy типы в стандартные Python типы."""
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    elif isinstance(obj, tuple):
        return tuple(convert_numpy_types(item) for item in obj)
    elif isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    else:
        return obj

def easyocr_result_to_structured(result_list):
    """
    Преобразует результат easyocr (с detail=1) в структурированный список словарей.
    """
    structured_results = []
    for item in result_list:
        # item = [bbox, text, confidence]
        bbox, text, conf = item

        # bbox - это [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]
        # или [x1, y1, x2, y2] в зависимости от настроек, но detail=1 обычно даёт 4 точки
        # Найдем min/max для получения прямоугольника (x, y, width, height)
        bbox_array = np.array(bbox)
        min_coords = np.min(bbox_array, axis=0)
        max_coords = np.max(bbox_array, axis=0)

        x_min, y_min = min_coords
        x_max, y_max = max_coords

        x = x_min
        y = y_min
        width = x_max - x_min
        height = y_max - y_min

        # Создаем структурированный словарь
        structured_item = {
            "rect": {
                "x": x,
                "y": y,
                "width": width,
                "height": height
            },
            "value": text,
            "prob": conf
        }
        # Преобразуем numpy типы внутри новой структуры
        structured_results.append(convert_numpy_types(structured_item))

    return structured_results


@app.route('/process_image', methods=['POST'])
def process_image():
    try:
        # Ожидаем изображение в формате multipart/form-data под ключом 'image'
        if 'image' not in request.files:
            return jsonify({"error": "No image file provided"}), 400

        file = request.files['image']
        if file.filename == '':
            return jsonify({"error": "Empty filename"}), 400

        # Читаем изображение как байты
        image_bytes = file.read()

        # Конвертируем байты в numpy array с помощью cv2
        nparr = np.frombuffer(image_bytes, np.uint8)
        image_np = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        image_np = cv2.cvtColor(image_np, cv2.COLOR_BGR2RGB)

        # Выполняем OCR
        result = reader.readtext(image_np, detail=1) # Координаты, текст, уверенность

        # Преобразуем результат в структурированный формат
        structured_result = easyocr_result_to_structured(result)

        # Возвращаем результат
        return jsonify({"result": structured_result})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    app.run(host='0.0.0.0', port=port, debug=False)
