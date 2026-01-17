import os
import logging
import qrcode
from io import BytesIO
import base64
from flask import Flask, render_template, request, jsonify, url_for
from flask_sqlalchemy import SQLAlchemy
from googletrans import Translator, LANGUAGES
from functools import lru_cache

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET")

# Configure SQLAlchemy
db_url = os.environ.get("DATABASE_URL")
if not db_url:
    raise ValueError("DATABASE_URL is not set in environment variables")
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Initialize database and translator
db = SQLAlchemy(app)
translator = Translator()

def generate_qr_code(url):
    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=10, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode()

@lru_cache(maxsize=100)
def cached_translate(text, src, dest):
    try:
        result = translator.translate(text, src=src, dest=dest)
        return result.text if result else "Translation unavailable"
    except Exception as e:
        logger.error(f"Translation error: {e}")
        return "Translation unavailable"

@app.route('/')
def index():
    from models import Translation
    recent_translations = Translation.query.order_by(Translation.created_at.desc()).limit(5).all()
    website_url = request.url_root
    qr_code = generate_qr_code(website_url)
    return render_template('index.html', languages=LANGUAGES, translations=recent_translations, qr_code=qr_code, website_url=website_url)

@app.route('/translate', methods=['POST'])
def translate():
    try:
        data = request.get_json()
        text = data.get('text', '')
        source_lang = data.get('source_lang', 'auto')
        target_lang = data.get('target_lang', 'en')

        if not text:
            return jsonify({'error': 'No text provided'}), 400

        translated_text = cached_translate(text, source_lang, target_lang)
        if translated_text:
            from models import Translation
            translation = Translation(source_text=text, translated_text=translated_text, source_language=source_lang, target_language=target_lang)
            db.session.add(translation)
            db.session.commit()
            return jsonify({'translation': translated_text, 'history': translation.to_dict()})
        else:
            return jsonify({'error': 'Translation failed'}), 500
    except Exception as e:
        logger.error(f"Translation request error: {e}")
        return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
