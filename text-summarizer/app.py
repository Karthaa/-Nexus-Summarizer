from flask import Flask, render_template, request, jsonify
import os
from datetime import datetime
import json

app = Flask(__name__)

# Ensure required directories exist
os.makedirs('summaries', exist_ok=True)
os.makedirs('templates', exist_ok=True)
os.makedirs('static/css', exist_ok=True)

def extract_sentences(text):
    """Extract sentences from text"""
    sentences = []
    current = ""
    for char in text:
        current += char
        if char in '.!?' and len(current.strip()) > 10:
            sentences.append(current.strip())
            current = ""
    if current.strip():
        sentences.append(current.strip())
    return sentences

def calculate_word_frequency(text):
    """Calculate word frequency scores"""
    words = text.lower().split()
    stopwords = {'the', 'is', 'at', 'which', 'on', 'a', 'an', 'and', 'or', 'but', 'in', 'with', 'to', 'for', 'of', 'as', 'by', 'that', 'this', 'it', 'from', 'be', 'are', 'was', 'were', 'been', 'have', 'has', 'had', 'do', 'does', 'did'}
    
    frequency = {}
    for word in words:
        word = word.strip('.,!?;:"()[]{}')
        if word and word not in stopwords and len(word) > 2:
            frequency[word] = frequency.get(word, 0) + 1
    
    return frequency

def score_sentences(sentences, word_freq):
    """Score sentences based on word frequency"""
    sentence_scores = {}
    
    for i, sentence in enumerate(sentences):
        words = sentence.lower().split()
        score = 0
        word_count = 0
        
        for word in words:
            word = word.strip('.,!?;:"()[]{}')
            if word in word_freq:
                score += word_freq[word]
                word_count += 1
        
        if word_count > 0:
            sentence_scores[i] = score / word_count
    
    return sentence_scores

def summarize_text(text, num_sentences=3):
    """Generate summary of text"""
    if not text or len(text.strip()) < 50:
        return "Text too short to summarize. Please provide longer text.", {}
    
    sentences = extract_sentences(text)
    
    if len(sentences) <= num_sentences:
        return ' '.join(sentences), {'sentences': len(sentences), 'words': len(text.split())}
    
    word_freq = calculate_word_frequency(text)
    sentence_scores = score_sentences(sentences, word_freq)
    
    top_sentences = sorted(sentence_scores.items(), key=lambda x: x[1], reverse=True)[:num_sentences]
    top_sentences = sorted(top_sentences, key=lambda x: x[0])
    
    summary = ' '.join([sentences[i] for i, _ in top_sentences])
    
    stats = {
        'original_sentences': len(sentences),
        'summary_sentences': num_sentences,
        'original_words': len(text.split()),
        'summary_words': len(summary.split()),
        'compression_ratio': round((1 - len(summary.split()) / len(text.split())) * 100, 1)
    }
    
    return summary, stats

def save_summary(text, summary, stats):
    """Save summary to file"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"summaries/summary_{timestamp}.json"
    
    data = {
        'timestamp': datetime.now().isoformat(),
        'original_text': text,
        'summary': summary,
        'statistics': stats
    }
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    return filename

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/summarize', methods=['POST'])
def summarize():
    data = request.get_json()
    text = data.get('text', '')
    num_sentences = int(data.get('sentences', 3))
    
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    summary, stats = summarize_text(text, num_sentences)
    
    # Save to file
    filename = save_summary(text, summary, stats)
    
    return jsonify({
        'summary': summary,
        'stats': stats,
        'saved_to': filename
    })

@app.route('/history')
def history():
    """Get list of saved summaries"""
    files = []
    if os.path.exists('summaries'):
        for f in sorted(os.listdir('summaries'), reverse=True)[:10]:
            if f.endswith('.json'):
                filepath = os.path.join('summaries', f)
                with open(filepath, 'r', encoding='utf-8') as file:
                    data = json.load(file)
                    files.append({
                        'filename': f,
                        'timestamp': data.get('timestamp'),
                        'preview': data.get('summary', '')[:100] + '...'
                    })
    return jsonify(files)

if __name__ == '__main__':
    # Create HTML template
    html_content = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Nexus Summarizer - AI Text Intelligence</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
            color: #333;
        }

        .container {
            max-width: 900px;
            margin: 0 auto;
        }

        .header {
            text-align: center;
            margin-bottom: 40px;
            animation: fadeInDown 0.8s ease;
        }

        .header h1 {
            color: white;
            font-size: 3em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.2);
        }

        .header .tagline {
            color: rgba(255,255,255,0.9);
            font-size: 1.2em;
            font-weight: 300;
        }

        .card {
            background: white;
            border-radius: 20px;
            padding: 35px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            margin-bottom: 30px;
            animation: fadeInUp 0.8s ease;
        }

        .input-group {
            margin-bottom: 25px;
        }

        label {
            display: block;
            margin-bottom: 10px;
            font-weight: 600;
            color: #667eea;
            font-size: 1.1em;
        }

        textarea {
            width: 100%;
            padding: 15px;
            border: 2px solid #e0e0e0;
            border-radius: 12px;
            font-size: 16px;
            font-family: inherit;
            resize: vertical;
            min-height: 180px;
            transition: all 0.3s ease;
        }

        textarea:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102,126,234,0.1);
        }

        .controls {
            display: flex;
            gap: 20px;
            align-items: center;
            margin-bottom: 25px;
            flex-wrap: wrap;
        }

        .slider-group {
            flex: 1;
            min-width: 200px;
        }

        input[type="range"] {
            width: 100%;
            height: 6px;
            border-radius: 5px;
            background: #e0e0e0;
            outline: none;
            -webkit-appearance: none;
        }

        input[type="range"]::-webkit-slider-thumb {
            -webkit-appearance: none;
            appearance: none;
            width: 20px;
            height: 20px;
            border-radius: 50%;
            background: #667eea;
            cursor: pointer;
            transition: all 0.3s ease;
        }

        input[type="range"]::-webkit-slider-thumb:hover {
            transform: scale(1.2);
            background: #764ba2;
        }

        .slider-value {
            display: inline-block;
            background: #667eea;
            color: white;
            padding: 5px 15px;
            border-radius: 20px;
            font-weight: 600;
            margin-left: 10px;
        }

        button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 15px 40px;
            border-radius: 30px;
            font-size: 1.1em;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(102,126,234,0.4);
        }

        button:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(102,126,234,0.6);
        }

        button:active {
            transform: translateY(0);
        }

        button:disabled {
            opacity: 0.6;
            cursor: not-allowed;
        }

        .result {
            display: none;
            animation: fadeInUp 0.5s ease;
        }

        .result.show {
            display: block;
        }

        .summary-box {
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            padding: 25px;
            border-radius: 15px;
            margin-bottom: 20px;
            border-left: 5px solid #667eea;
        }

        .summary-box h3 {
            color: #667eea;
            margin-bottom: 15px;
            font-size: 1.3em;
        }

        .summary-text {
            line-height: 1.8;
            color: #333;
            font-size: 1.05em;
        }

        .stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-top: 20px;
        }

        .stat-card {
            background: white;
            padding: 20px;
            border-radius: 12px;
            text-align: center;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }

        .stat-value {
            font-size: 2em;
            font-weight: 700;
            color: #667eea;
            display: block;
        }

        .stat-label {
            color: #666;
            font-size: 0.9em;
            margin-top: 5px;
        }

        .loading {
            display: none;
            text-align: center;
            padding: 20px;
        }

        .loading.show {
            display: block;
        }

        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #667eea;
            border-radius: 50%;
            width: 50px;
            height: 50px;
            animation: spin 1s linear infinite;
            margin: 0 auto;
        }

        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }

        @keyframes fadeInDown {
            from {
                opacity: 0;
                transform: translateY(-30px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        @keyframes fadeInUp {
            from {
                opacity: 0;
                transform: translateY(30px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        .char-count {
            text-align: right;
            color: #999;
            font-size: 0.9em;
            margin-top: 5px;
        }

        .success-message {
            background: #4caf50;
            color: white;
            padding: 15px;
            border-radius: 10px;
            margin-bottom: 20px;
            display: none;
            animation: fadeInUp 0.5s ease;
        }

        .success-message.show {
            display: block;
        }

        @media (max-width: 768px) {
            .header h1 {
                font-size: 2em;
            }
            
            .card {
                padding: 20px;
            }
            
            .controls {
                flex-direction: column;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>⚡ Nexus Summarizer</h1>
            <p class="tagline">Intelligent Text Compression • Extract What Matters</p>
        </div>

        <div class="card">
            <div class="input-group">
                <label for="inputText">📝 Paste Your Text Here</label>
                <textarea id="inputText" placeholder="Enter or paste the text you want to summarize... (minimum 50 characters)"></textarea>
                <div class="char-count">
                    <span id="charCount">0</span> characters
                </div>
            </div>

            <div class="controls">
                <div class="slider-group">
                    <label>📊 Summary Length: <span class="slider-value" id="sentenceValue">3</span> sentences</label>
                    <input type="range" id="sentenceSlider" min="2" max="10" value="3">
                </div>
                <button id="summarizeBtn">🚀 Generate Summary</button>
            </div>

            <div class="loading" id="loading">
                <div class="spinner"></div>
                <p style="margin-top: 15px; color: #667eea;">Processing your text...</p>
            </div>

            <div class="success-message" id="successMsg">
                ✅ Summary generated and saved successfully!
            </div>

            <div class="result" id="result">
                <div class="summary-box">
                    <h3>📄 Summary</h3>
                    <div class="summary-text" id="summaryText"></div>
                </div>

                <div class="stats" id="stats"></div>
            </div>
        </div>
    </div>

    <script>
        const inputText = document.getElementById('inputText');
        const charCount = document.getElementById('charCount');
        const sentenceSlider = document.getElementById('sentenceSlider');
        const sentenceValue = document.getElementById('sentenceValue');
        const summarizeBtn = document.getElementById('summarizeBtn');
        const loading = document.getElementById('loading');
        const result = document.getElementById('result');
        const summaryText = document.getElementById('summaryText');
        const stats = document.getElementById('stats');
        const successMsg = document.getElementById('successMsg');

        inputText.addEventListener('input', () => {
            charCount.textContent = inputText.value.length;
        });

        sentenceSlider.addEventListener('input', (e) => {
            sentenceValue.textContent = e.target.value;
        });

        summarizeBtn.addEventListener('click', async () => {
            const text = inputText.value.trim();
            
            if (!text) {
                alert('Please enter some text to summarize!');
                return;
            }

            if (text.length < 50) {
                alert('Text is too short. Please enter at least 50 characters.');
                return;
            }

            summarizeBtn.disabled = true;
            loading.classList.add('show');
            result.classList.remove('show');
            successMsg.classList.remove('show');

            try {
                const response = await fetch('/summarize', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        text: text,
                        sentences: sentenceSlider.value
                    })
                });

                const data = await response.json();

                if (response.ok) {
                    summaryText.textContent = data.summary;
                    
                    stats.innerHTML = `
                        <div class="stat-card">
                            <span class="stat-value">${data.stats.original_words}</span>
                            <span class="stat-label">Original Words</span>
                        </div>
                        <div class="stat-card">
                            <span class="stat-value">${data.stats.summary_words}</span>
                            <span class="stat-label">Summary Words</span>
                        </div>
                        <div class="stat-card">
                            <span class="stat-value">${data.stats.compression_ratio}%</span>
                            <span class="stat-label">Compressed</span>
                        </div>
                        <div class="stat-card">
                            <span class="stat-value">${data.stats.original_sentences}</span>
                            <span class="stat-label">Original Sentences</span>
                        </div>
                    `;

                    successMsg.classList.add('show');
                    result.classList.add('show');
                    
                    setTimeout(() => {
                        successMsg.classList.remove('show');
                    }, 3000);
                } else {
                    alert('Error: ' + data.error);
                }
            } catch (error) {
                alert('An error occurred. Please try again.');
                console.error(error);
            } finally {
                loading.classList.remove('show');
                summarizeBtn.disabled = false;
            }
        });
    </script>
</body>
</html>'''
    
    with open('templates/index.html', 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print("=" * 60)
    print("🚀 NEXUS SUMMARIZER STARTING...")
    print("=" * 60)
    print("✅ Server ready at: http://127.0.0.1:5000")
    print("📁 Summaries will be saved in: ./summaries/")
    print("=" * 60)
    
    app.run(debug=True)