import os
import hashlib
import yaml
from pathlib import Path
from collections import defaultdict
from flask import Flask, render_template, request, redirect, url_for, jsonify

app = Flask(__name__)

IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp', '.arw', '.raw', '.nef', '.cr2', '.heic'}
VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm', '.mts'}

class DuplicateFinder:
    def __init__(self, root_dir, config_file='duplicate_config.yaml'):
        self.root_dir = Path(root_dir)
        self.config_file = Path(config_file)
        self.file_list = []
        self.file_hashes = {}
        self.duplicates = defaultdict(list)
        self.load_config()

    def load_config(self):
        if self.config_file.exists():
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                if config:
                    self.file_list = config.get('file_list', [])
                    self.file_hashes = config.get('file_hashes', {})

    def save_config(self):
        config = {
            'file_list': self.file_list,
            'file_hashes': self.file_hashes
        }
        with open(self.config_file, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, allow_unicode=True)

    def is_media_file(self, filepath):
        ext = filepath.suffix.lower()
        return ext in IMAGE_EXTENSIONS or ext in VIDEO_EXTENSIONS

    def scan_files(self):
        self.file_list = []
        for root, dirs, files in os.walk(self.root_dir):
            for file in files:
                filepath = Path(root) / file
                if self.is_media_file(filepath):
                    self.file_list.append(str(filepath))
        self.save_config()
        return len(self.file_list)

    def calculate_sha256(self, filepath):
        hash_sha256 = hashlib.sha256()
        try:
            with open(filepath, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception as e:
            return None

    def compute_hashes(self):
        if not self.file_list:
            return 0
        self.file_hashes = {}
        for filepath in self.file_list:
            file_hash = self.calculate_sha256(filepath)
            if file_hash:
                self.file_hashes[filepath] = file_hash
        self.save_config()
        return len(self.file_hashes)

    def find_duplicates(self):
        if not self.file_hashes:
            return {}
        hash_map = defaultdict(list)
        for filepath, file_hash in self.file_hashes.items():
            hash_map[file_hash].append(filepath)
        self.duplicates = {h: files for h, files in hash_map.items() if len(files) > 1}
        return self.duplicates

    def get_file_size(self, filepath):
        try:
            return Path(filepath).stat().st_size
        except:
            return 0

finder = DuplicateFinder(os.getcwd())

@app.route('/')
def index():
    duplicates = finder.find_duplicates()
    duplicate_list = []
    for file_hash, files in duplicates.items():
        files_with_info = []
        for f in files:
            files_with_info.append({
                'path': f,
                'size': finder.get_file_size(f),
                'name': Path(f).name
            })
        duplicate_list.append({
            'hash': file_hash,
            'files': files_with_info
        })
    return render_template('index.html', duplicates=duplicate_list, file_count=len(finder.file_list), hash_count=len(finder.file_hashes))

@app.route('/scan')
def scan():
    count = finder.scan_files()
    return redirect(url_for('index'))

@app.route('/compute')
def compute():
    count = finder.compute_hashes()
    return redirect(url_for('index'))

@app.route('/delete', methods=['POST'])
def delete():
    data = request.json
    files_to_delete = data.get('files', [])
    deleted = []
    failed = []
    
    for f in files_to_delete:
        try:
            Path(f).unlink()
            deleted.append(f)
            if f in finder.file_list:
                finder.file_list.remove(f)
            if f in finder.file_hashes:
                del finder.file_hashes[f]
        except Exception as e:
            failed.append(f)
    
    finder.save_config()
    return jsonify({'deleted': deleted, 'failed': failed})

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
