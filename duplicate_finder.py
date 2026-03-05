import os
import hashlib
import yaml
from pathlib import Path
from tqdm import tqdm
from collections import defaultdict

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
        print(f"正在扫描目录: {self.root_dir}")
        self.file_list = []
        
        for root, dirs, files in os.walk(self.root_dir):
            for file in files:
                filepath = Path(root) / file
                if self.is_media_file(filepath):
                    self.file_list.append(str(filepath))
        
        print(f"找到 {len(self.file_list)} 个媒体文件")
        self.save_config()
        return self.file_list

    def calculate_sha256(self, filepath):
        hash_sha256 = hashlib.sha256()
        try:
            with open(filepath, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception as e:
            print(f"计算哈希时出错 {filepath}: {e}")
            return None

    def compute_hashes(self):
        if not self.file_list:
            print("请先扫描文件")
            return
        
        print("正在计算文件哈希值...")
        self.file_hashes = {}
        
        for filepath in tqdm(self.file_list, desc="计算哈希"):
            file_hash = self.calculate_sha256(filepath)
            if file_hash:
                self.file_hashes[filepath] = file_hash
        
        self.save_config()
        print(f"已计算 {len(self.file_hashes)} 个文件的哈希值")

    def find_duplicates(self):
        if not self.file_hashes:
            print("请先计算哈希值")
            return
        
        hash_map = defaultdict(list)
        for filepath, file_hash in self.file_hashes.items():
            hash_map[file_hash].append(filepath)
        
        self.duplicates = {h: files for h, files in hash_map.items() if len(files) > 1}
        return self.duplicates

    def display_duplicates(self):
        if not self.duplicates:
            print("没有找到重复文件")
            return
        
        print(f"\n找到 {len(self.duplicates)} 组重复文件:\n")
        for idx, (file_hash, files) in enumerate(self.duplicates.items(), 1):
            print(f"第 {idx} 组 (哈希: {file_hash[:16]}...):")
            for file_idx, filepath in enumerate(files, 1):
                size = Path(filepath).stat().st_size
                print(f"  {file_idx}. {filepath} ({size / 1024 / 1024:.2f} MB)")
            print()

    def interactive_delete(self):
        if not self.duplicates:
            print("没有重复文件可删除")
            return
        
        print("\n" + "="*60)
        print("重复文件删除工具")
        print("="*60)
        
        for idx, (file_hash, files) in enumerate(self.duplicates.items(), 1):
            print(f"\n--- 第 {idx} 组 ---")
            print("请选择要保留的文件（输入编号，保留一个，其他删除）:")
            print("输入 0 跳过此组")
            
            for file_idx, filepath in enumerate(files, 1):
                size = Path(filepath).stat().st_size
                print(f"  {file_idx}. {filepath} ({size / 1024 / 1024:.2f} MB)")
            
            while True:
                try:
                    choice = input("\n请输入选择: ").strip()
                    if choice == '0':
                        print("跳过此组")
                        break
                    
                    keep_idx = int(choice)
                    if 1 <= keep_idx <= len(files):
                        keep_file = files[keep_idx - 1]
                        delete_files = [f for f in files if f != keep_file]
                        
                        print(f"\n将保留: {keep_file}")
                        print(f"将删除:")
                        for f in delete_files:
                            print(f"  - {f}")
                        
                        confirm = input("\n确认删除? (y/n): ").strip().lower()
                        if confirm == 'y':
                            for f in delete_files:
                                try:
                                    Path(f).unlink()
                                    print(f"已删除: {f}")
                                    if f in self.file_list:
                                        self.file_list.remove(f)
                                    if f in self.file_hashes:
                                        del self.file_hashes[f]
                                except Exception as e:
                                    print(f"删除失败 {f}: {e}")
                            self.save_config()
                        else:
                            print("取消删除")
                        break
                    else:
                        print("无效的选择，请重试")
                except ValueError:
                    print("请输入有效的数字")

    def keyword_based_delete(self):
        if not self.duplicates:
            print("没有重复文件可删除")
            return
        
        print("\n" + "="*60)
        print("关键词删除模式")
        print("="*60)
        print("说明：输入路径关键词，删除包含该关键词且文件名最长的重复文件")
        print("输入 'q' 退出此模式\n")
        
        while True:
            keyword = input("请输入路径关键词: ").strip()
            if keyword.lower() == 'q':
                break
            if not keyword:
                print("关键词不能为空")
                continue
            
            files_to_delete = []
            
            for file_hash, files in self.duplicates.items():
                matching_files = [f for f in files if keyword in f]
                if len(matching_files) >= 1:
                    if len(matching_files) >= 2:
                        matching_files.sort(key=lambda x: len(Path(x).name), reverse=True)
                        delete_candidate = matching_files[0]
                        files_to_delete.append(delete_candidate)
                    else:
                        other_files = [f for f in files if f not in matching_files]
                        if other_files:
                            files_to_delete.append(matching_files[0])
            
            if not files_to_delete:
                print(f"没有找到包含关键词 '{keyword}' 的重复文件")
                continue
            
            print(f"\n找到 {len(files_to_delete)} 个文件将被删除:")
            for idx, f in enumerate(files_to_delete, 1):
                size = Path(f).stat().st_size
                print(f"  {idx}. {f} ({size / 1024 / 1024:.2f} MB)")
            
            confirm = input("\n确认删除这些文件? (y/n): ").strip().lower()
            if confirm == 'y':
                for f in files_to_delete:
                    try:
                        Path(f).unlink()
                        print(f"已删除: {f}")
                        if f in self.file_list:
                            self.file_list.remove(f)
                        if f in self.file_hashes:
                            del self.file_hashes[f]
                    except Exception as e:
                        print(f"删除失败 {f}: {e}")
                self.save_config()
                self.find_duplicates()
            else:
                print("取消删除")

def main():
    import sys
    
    root_dir = os.getcwd()
    if len(sys.argv) > 1:
        root_dir = sys.argv[1]
    
    finder = DuplicateFinder(root_dir)
    
    while True:
        print("\n" + "="*60)
        print("重复文件查找工具")
        print("="*60)
        print("1. 扫描媒体文件")
        print("2. 计算哈希值")
        print("3. 查找重复文件")
        print("4. 显示重复文件")
        print("5. 交互式删除")
        print("6. 关键词删除模式")
        print("7. 退出")
        
        choice = input("\n请选择操作: ").strip()
        
        if choice == '1':
            finder.scan_files()
        elif choice == '2':
            finder.compute_hashes()
        elif choice == '3':
            duplicates = finder.find_duplicates()
            if duplicates:
                print(f"找到 {len(duplicates)} 组重复文件")
            else:
                print("没有找到重复文件")
        elif choice == '4':
            finder.display_duplicates()
        elif choice == '5':
            finder.interactive_delete()
        elif choice == '6':
            finder.keyword_based_delete()
        elif choice == '7':
            print("退出")
            break
        else:
            print("无效的选择")

if __name__ == '__main__':
    main()
