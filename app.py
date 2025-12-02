import os
from flask import Flask, render_template, request, redirect, url_for
import google.generativeai as genai
from werkzeug.utils import secure_filename

app = Flask(__name__)

# --- КОНФІГУРАЦІЯ ---
# Вставте ваш API ключ сюди або використовуйте os.getenv('GOOGLE_API_KEY')
GOOGLE_API_KEY = os.getenv("API_KEY")
genai.configure(api_key=GOOGLE_API_KEY)

# Налаштування папки завантажень
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'mp3', 'wav', 'm4a'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Створюємо папку, якщо її немає
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def analyze_audio_with_gemini(file_path):
    """Відправляє аудіо в Gemini і отримує опис."""
    try:
        # 1. Визначаємо MIME-тип вручну на основі розширення файлу
        # Це найнадійніший спосіб для цього завдання
        extension = file_path.split('.')[-1].lower()
        
        mime_types = {
            'mp3': 'audio/mpeg',
            'wav': 'audio/wav',
            'm4a': 'audio/mp4',
            'ogg': 'audio/ogg'
        }
        
        # Отримуємо тип або ставимо 'audio/mpeg' за замовчуванням
        mime_type = mime_types.get(extension, 'audio/mpeg')

        # 2. Завантажуємо файл, явно вказуючи mime_type
        print(f"Завантаження файлу: {file_path} як {mime_type}...") # Для дебагу
        audio_file = genai.upload_file(path=file_path, mime_type=mime_type)
        
        # 3. Вибираємо модель
        model = genai.GenerativeModel('gemini-2.0-flash')
        
        # 4. Формуємо промпт
        prompt = """
        Прослухай цей аудіофайл. Це музичний трек.
        1. Визнач жанр (наприклад: Рок, Поп, Джаз, Класика, Електроніка).
        2. Опиши настрій (наприклад: Веселий, Сумний, Енергійний, Спокійний).
        3. Дай коротку рекомендацію, для чого цей трек підходить (наприклад: для вечірки, для навчання, для сну, для тренування).
        
        Відповідь дай у такому форматі:
        Жанр: [Твій варіант]
        Настрій: [Твій варіант]
        Вердикт: [Твоя рекомендація]
        """
        
        # 5. Генеруємо відповідь
        response = model.generate_content([prompt, audio_file])
        
        return response.text
    except Exception as e:
        # Виводимо повну помилку в консоль для дебагу
        print(f"ERROR DETAILS: {e}")
        return f"Помилка аналізу: {str(e)}"

@app.route('/', methods=['GET', 'POST'])
def index():
    result = None
    if request.method == 'POST':
        # Перевірка чи є файл
        if 'file' not in request.files:
            return redirect(request.url)
        
        file = request.files['file']
        
        if file.filename == '' or not allowed_file(file.filename):
            return render_template('index.html', error="Невірний формат файлу. Тільки mp3, wav, m4a")

        if file:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Аналіз через Gemini
            result = analyze_audio_with_gemini(filepath)
            
            # Видаляємо локальний файл після обробки, щоб не забивати місце
            os.remove(filepath)
            
    return render_template('index.html', result=result)

if __name__ == '__main__':
    app.run(debug=True)
    