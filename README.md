# 智能座舱语音可见可说测试工具

这是一个基于 Python 和 PyQt6 开发的桌面应用，用于测试智能座舱的语音可见性和可说性功能。

## 功能特性

### 核心功能
- ✅ **ADB 屏幕采集**：通过 ADB 实时采集车载屏幕画面（中控/副驾）
- ✅ **投屏显示**：支持大图片滚动查看，每秒自动刷新
- ✅ **区域选择**：鼠标拖拽选择感兴趣区域，带视觉矩形框提示
- ✅ **OCR 识别**：使用 PaddleOCR 识别选中区域文本（多语言支持）
- ✅ **TTS 播放**：文本转语音并通过外接设备播放
- ✅ **音频匹配**：从数据库匹配预录音频文件播放
- ✅ **实时状态**：左下角显示用户选择和操作进度

### TTS 引擎支持

#### 默认：pyttsx3（轻量级）
- ✅ 无需下载模型
- ✅ 系统自带 TTS
- ⚠️ 音质一般

#### 可选：Coqui XTTS（高质量）
- ✅ 神经网络 TTS，音质接近真人
- ✅ 支持中英日韩等多语言
- ⚠️ 首次使用需下载约 2GB 模型
- ⚠️ 建议使用 GPU 以获得最佳性能

## 安装步骤

### 1. 克隆项目
```bash
cd smart_cockpit_voice_tester
```

### 2. 创建虚拟环境（推荐）
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows
```

### 3. 安装依赖

#### 默认安装（使用 pyttsx3）
```bash
pip install -r requirements.txt
```

#### 可选：使用 XTTS（高质量 TTS）
如果想使用 XTTS，取消 `requirements.txt` 中以下行的注释：
```
# TTS>=0.22.0
```
改为：
```
TTS>=0.22.0
```

然后安装：
```bash
pip install -r requirements.txt
```

### 4. 安装 ADB
确保系统已安装 ADB 并添加到环境变量：
```bash
adb version  # 验证 ADB 是否可用
```

## 使用方法

### 1. 启动应用
```bash
python main.py
```

### 2. 配置设备
1. 在右侧控制面板选择：
   - **屏幕类型**：中控屏幕或副驾屏幕
   - **车型项目**：选择目标车型
   - **测试语言**：OCR/TTS 使用的语言

2. 在 `config/vehicles.json` 中配置车型和 ADB 连接信息：
```json
{
  "vehicles": [
    {
      "id": "vehicle_a",
      "name": "车型 A",
      "screens": {
        "center": {
          "adb_serial": "192.168.1.10:5555",
          "display_id": 0,
          "description": "中控屏幕"
        },
        "passenger": {
          "adb_serial": "192.168.1.10:5555",
          "display_id": 1,
          "description": "副驾屏幕"
        }
      }
    }
  ]
}
```

### 3. 测试流程
1. **自动投屏**：应用自动每 1 秒刷新屏幕画面
2. **区域选择**：
   - 鼠标左键拖拽选择感兴趣区域
   - 选择时自动锁定屏幕刷新
   - 松开鼠标后自动截图并识别
3. **OCR 识别**：自动识别选中区域文本
4. **音频输出**：
   - **方式 1**：TTS 将文本转换为语音播放
   - **方式 2**：从数据库匹配预录音频播放

### 4. 设置
点击右侧"设置"按钮可配置：
- ADB 路径
- 刷新间隔（100-5000ms）
- TTS 引擎选择（pyttsx3 或 XTTS）
- 音频输出设备（外接人工嘴）

## 项目结构

```
smart_cockpit_voice_tester/
├── main.py                     # 应用入口
├── requirements.txt            # 依赖清单
├── config/
│   ├── settings.py             # 配置管理
│   └── vehicles.json           # 车型定义
├── core/
│   ├── adb_controller.py       # ADB 屏幕采集
│   ├── ocr_engine.py           # PaddleOCR 封装
│   ├── tts_engine.py           # TTS 引擎（pyttsx3 + XTTS）
│   └── audio_player.py         # 音频播放
├── database/
│   ├── models.py               # 数据库模型
│   └── audio_repository.py     # 音频文件查询
├── ui/
│   ├── main_window.py          # 主窗口
│   ├── screen_viewer.py        # 投屏显示
│   ├── control_panel.py        # 控制面板
│   ├── status_bar.py           # 状态显示
│   └── dialogs/
│       ├── audio_selection.py  # 音频选择对话框
│       └── settings_dialog.py  # 设置对话框
├── screenshots/                # 截图保存目录
├── temp/                       # 临时音频文件
└── tests/                      # 单元测试
```

## 数据库管理

### 添加音频文件到数据库

```python
from database import AudioRepository

repo = AudioRepository()

# 添加音频文件
repo.create(
    text_pattern="返回主页",
    language="Chinese",
    file_path="/path/to/audio/back_home.wav",
    description="返回主页按钮语音"
)
```

### 查询音频文件

```python
# 查找匹配的音频
results = repo.find_by_text("返回主页", "Chinese")

for audio in results:
    print(f"{audio.description}: {audio.file_path}")
```

## TTS 引擎对比

| 特性 | pyttsx3 | Coqui XTTS |
|------|---------|------------|
| 音质 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| 安装大小 | ~1MB | ~2GB |
| 首次启动 | 立即可用 | 需下载模型 |
| 性能要求 | CPU | GPU推荐 |
| 多语言支持 | ✅ | ✅ |
| 离线使用 | ✅ | ✅ |

### 如何切换 TTS 引擎？

1. **通过设置界面**：
   - 点击右侧"设置"按钮
   - 选择 TTS 引擎（pyttsx3 或 XTTS）
   - 点击确定保存

2. **通过配置文件**：
   编辑 `config/settings.json`：
   ```json
   {
     "tts_engine": "pyttsx3"  // 或 "xtts"
   }
   ```

## 常见问题

### 1. ADB 连接失败
- 确保设备已通过 USB 或网络连接
- 运行 `adb devices` 检查设备列表
- 检查 `config/vehicles.json` 中的 `adb_serial` 配置

### 2. OCR 识别不准确
- 确保选择的语言与屏幕文本匹配
- 尽量选择清晰、完整的文本区域
- PaddleOCR 首次运行会下载模型（约 100MB）

### 3. TTS 无声音
- 检查音频输出设备选择（设置 → 音频设置）
- 确保外接设备已连接
- pyttsx3 在某些系统可能需要额外配置

### 4. XTTS 下载慢
- 首次使用 XTTS 需下载约 2GB 模型
- 可以使用国内镜像加速：
  ```bash
  export HF_ENDPOINT=https://hf-mirror.com
  ```

## 系统要求

- **操作系统**：Windows, macOS, Linux
- **Python**：3.10+
- **内存**：4GB+（XTTS 建议 8GB+）
- **GPU**：可选（XTTS 建议使用）

## 开发计划

- [ ] 添加测试用例（目标覆盖率 ≥ 80%）
- [ ] 支持录制音频并添加到数据库
- [ ] 批量测试模式
- [ ] 导出测试报告
- [ ] 支持更多 OCR 引擎

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
