# Duplicate File Detect

重复图片和视频文件检测与删除工具，支持命令行和网页界面两种模式。

## 功能特性

- 🔍 递归扫描目录中的图片和视频文件
- 🔐 使用 SHA256 哈希值精确检测重复文件
- 📊 进度条显示哈希计算进度
- 💾 YAML 配置保存，支持断点续传
- 🖥️ 命令行交互式删除
- 🌐 网页可视化界面，支持批量勾选删除

## 支持的文件格式

### 图片
.jpg, .jpeg, .png, .gif, .bmp, .tiff, .webp, .arw, .raw, .nef, .cr2, .heic

### 视频
.mp4, .avi, .mov, .mkv, .flv, .wmv, .webm, .mts

## 安装

```bash
pip install -r requirements.txt
```

## 使用方法

### 方式一：网页界面（推荐）

```bash
python web_app.py
```

然后打开浏览器访问：http://127.0.0.1:5000

**网页功能：**
1. 点击「扫描文件」扫描所有媒体文件
2. 点击「计算哈希」计算 SHA256 值
3. 勾选想要删除的文件（整行可点击）
4. 点击「删除选中的文件」批量删除

### 方式二：命令行

```bash
python duplicate_finder.py
```

**菜单选项：**
1. 扫描媒体文件
2. 计算哈希值
3. 查找重复文件
4. 显示重复文件
5. 交互式删除
6. 关键词删除模式
7. 退出

## 项目结构

```
duplicate-file-detect/
├── duplicate_finder.py    # 命令行版本
├── web_app.py             # Flask 网页版本
├── requirements.txt       # 依赖包
├── templates/
│   └── index.html        # 网页界面模板
├── .gitignore
└── README.md
```

## 依赖

- PyYAML >= 6.0
- tqdm >= 4.60.0
- Flask >= 2.0.0

## 注意事项

- 删除操作不可恢复，请谨慎操作
- 首次运行会生成 `duplicate_config.yaml` 保存扫描和哈希结果
