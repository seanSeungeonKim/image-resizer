# 📱 Mobile-Optimized Image Resizer

A **production-ready** command-line tool for resizing images with **mobile-first optimization**. Built with **comprehensive tests** and designed for **serverless deployment**.

[![Tests](https://img.shields.io/badge/tests-64%20passed-brightgreen)](.)
[![Coverage](https://img.shields.io/badge/coverage-91%25-brightgreen)](.)
[![Python](https://img.shields.io/badge/python-3.9+-blue)](.)

## 🚀 **Key Features**

### **📱 Mobile-First Design**
- **iPhone HEIC/HEIF** support (native camera format)
- **Android JPEG** optimization 
- **PNG screenshots** handling
- **Smart file size reduction** (45x-299x compression)
- **4K maximum dimensions** (mobile-appropriate)

### **🎯 Intelligent Resize Modes**
- **`fit`** - Resize within bounds, maintain aspect ratio *(default)*
- **`crop`** - Smart center crop to exact dimensions 
- **`exact`** - Exact dimensions (may distort)

### **⚡ Production Features**
- **Batch processing** with progress bars
- **JSON output** for API integration  
- **Quality optimization** (60-95 range for mobile)
- **Auto-naming** with descriptive filenames
- **Comprehensive error handling**

## 📦 **Quick Start**

```bash
# Setup (one-time)
./setup.sh

# Basic usage
python -m src.cli photo.jpg --width 800

# Mobile thumbnail
python -m src.cli IMG_1234.HEIC --width 300

# Square crop for social media  
python -m src.cli photo.jpg --width 400 --height 400 --mode crop

# Batch process entire folder
python -m src.cli photos/ --batch --width 800 --output-dir resized/
```

## 🧪 **Test Coverage: 91%**

**64 comprehensive tests** covering:
- ✅ Core image processing logic
- ✅ CLI interface functionality  
- ✅ Mobile format support (HEIC/JPEG/PNG)
- ✅ Error handling edge cases
- ✅ Batch processing scenarios
- ✅ Quality validation & bounds checking

```bash
# Run tests
pytest tests/ -v

# With coverage report
pytest tests/ --cov=src --cov-report=term-missing
```

## 📊 **Real Performance Results**

*From actual test with camera photo (3456×2592, 3.89MB):*

| **Use Case** | **Command** | **Result** | **Compression** |
|--------------|-------------|------------|-----------------|
| **📱 Mobile Thumbnail** | `--width 300` | 300×225 (0.01MB) | **299x smaller** |
| **🔲 Social Square** | `--width 400 --height 400 --mode crop` | 400×400 (0.03MB) | **151x smaller** |
| **🎯 Web Optimized** | `--width 800 --quality 90` | 800×600 (0.09MB) | **45x smaller** |

## 🛠️ **CLI Reference**

### **Basic Usage**
```bash
python -m src.cli INPUT_FILE [OPTIONS]
```

### **Essential Options**
```bash
-w, --width INTEGER          # Target width in pixels
-h, --height INTEGER         # Target height in pixels  
-m, --mode [fit|crop|exact]  # Resize mode (default: fit)
-q, --quality INTEGER        # JPEG quality 60-95 (default: 85)
-f, --format [JPEG|PNG]      # Output format (default: JPEG)
-o, --output TEXT            # Output file path (auto-generated if not specified)
```

### **Advanced Options**
```bash
-d, --output-dir TEXT        # Output directory for auto-naming
--batch                      # Process entire directory
--json                       # JSON output (for APIs)
-v, --verbose                # Detailed output
```

### **Example Commands**

```bash
# 📱 Mobile optimized (iPhone/Android)
python -m src.cli IMG_1234.HEIC --width 800 --quality 85

# 🔲 Social media ready  
python -m src.cli photo.jpg --width 1080 --height 1080 --mode crop

# 📊 API/JSON integration
python -m src.cli photo.jpg --width 400 --json

# 🚀 Batch processing
python -m src.cli photos/ --batch --width 800 --output-dir optimized/

# 🎯 Custom quality & format
python -m src.cli photo.png --width 600 --quality 90 --format PNG
```

## 🏗️ **Architecture**

**Built for serverless deployment** with clean separation:

```
src/
├── image_processor.py    # 🔧 Core processing engine (299 lines)
├── cli.py               # 💻 Command-line interface (344 lines)  
├── config.py            # ⚙️  Mobile-optimized settings (46 lines)
└── __init__.py          # 📦 Package definition

tests/                   # 🧪 Comprehensive test suite
├── test_image_processor.py   # Core logic tests
├── test_cli.py              # CLI interface tests  
├── test_config.py           # Configuration tests
└── conftest.py              # Shared test fixtures
```

## 🔧 **Mobile Format Support**

| **Platform** | **Camera Format** | **Screenshots** | **Status** |
|--------------|-------------------|-----------------|------------|
| **iPhone** | HEIC, HEIF | PNG | ✅ **Fully Supported** |
| **Android** | JPEG | PNG | ✅ **Fully Supported** |
| **Universal** | JPEG | PNG | ✅ **Optimized** |

## 🚀 **Ready for Phase 2: Serverless**

This codebase is **production-ready** for AWS Lambda deployment:

- ✅ **Programmatic API** (`resize_image_programmatic()`)
- ✅ **JSON input/output** for REST APIs
- ✅ **Error handling** with proper status codes
- ✅ **Mobile optimization** built-in
- ✅ **Memory efficient** processing
- ✅ **Comprehensive logging** capabilities

## 📈 **Development**

```bash
# Code quality
black src/ tests/           # Format code
flake8 src/ tests/          # Linting
mypy src/                   # Type checking

# Test documentation
docs/TEST_DOCUMENTATION.md  # Comprehensive test guide
```

---

**Built by Sean Seungeon Kim** • *Ready for serverless deployment* 🚀
