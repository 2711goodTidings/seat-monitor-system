# 自习室座位状态监测与预约系统 - 任务包A

## 项目简介

任务包A负责**目标检测与数据处理**，是系统视觉识别的基础模块。

主要职责：
- 收集整理自习室图片和视频数据
- 使用YOLO26n轻量级模型进行目标检测
- 检测人员、背包、电脑、书本等目标
- 生成检测结果供任务包B和C使用

## 快速开始

### 1. 环境配置

本机已配置项目内 Conda 环境：`.conda`，Python 版本为 3.11.15。后续建议直接使用该环境，避免 Python 3.13 与旧版 PyTorch / NumPy 不兼容。

```powershell
# 进入项目目录
cd D:\visual\seat-monitor-system

# 不激活环境，直接使用项目内 Python
.\.conda\python.exe --version

# 如需重装依赖
.\.conda\python.exe -m pip install -r requirements.txt
```

### 2. 测试检测

```powershell
# 快速跑通当前 data/videos 目录
.\run_demo.ps1 -MaxFrames 30

# 指定某个视频作为主 demo
.\run_demo.ps1 -Source data\videos\main_demo.mp4 -SkipFrames 3

# 如需完整逐帧检测，可把 SkipFrames 设为 1
.\run_demo.ps1 -Source data\videos\main_demo.mp4 -SkipFrames 1
```

检测输出会保存到 `outputs/videos/`，检测 JSON 日志会保存到 `outputs/logs/`。

## 项目结构

```
seat-monitor-system/
├── data/
│   ├── raw/              # 原始自习室图片和视频
│   ├── images/           # 训练用图片（如果需要微调）
│   ├── labels/           # YOLO标注文件
│   ├── videos/           # 测试视频
│   └── seats.json        # 座位区域配置
├── models/
│   └── yolo26n.pt        # YOLO26n预训练模型
├── src/
│   ├── detect.py         # 目标检测模块（主要代码）
│   └── utils.py          # 通用工具函数
├── outputs/
│   ├── frames/           # 检测结果图片
│   ├── videos/           # 检测结果视频
│   └── logs/             # 运行日志
├── requirements.txt      # Python依赖列表
└── README.md            # 本文件
```

## 核心模块

### detect.py

**YOLODetector 类**：
- `__init__()` - 初始化模型
- `detect()` - 单图检测
- `detect_video()` - 视频检测
- `get_detections_info()` - 提取检测信息

**使用示例**：

```python
from src.detect import YOLODetector

# 创建检测器
detector = YOLODetector(model_path="models/yolo26n.pt", conf_threshold=0.5)

# 检测单张图像
result = detector.detect("data/raw/classroom.jpg")
detections = detector.get_detections_info(result)

# 检测视频
results = detector.detect_video(
    "data/videos/test.mp4",
    output_path="outputs/videos/detected.mp4"
)
```

### utils.py

辅助工具函数：
- `load_seats_config()` - 加载座位配置
- `save_seats_config()` - 保存座位配置
- `point_in_polygon()` - 点在多边形内判断
- `find_seat_by_point()` - 根据点查找座位
- `draw_polygon()` - 绘制多边形
- `draw_bbox()` - 绘制检测框

## 数据准备

### 获取自习室视频/图片

1. **自己拍摄**（推荐）
   - 在学校自习室拍摄视频或照片
   - 保存到 `data/raw/` 目录
   - 注意隐私保护，避免清晰人脸

2. **使用测试数据**
   - 可从公开室内数据集下载样本
   - 放在 `data/images/` 或 `data/videos/` 目录

### 数据格式

- **图片**：JPG / PNG 格式
- **视频**：MP4 / AVI 格式
- **标注**：YOLO标准格式 (txt文件)

## 检测类别

系统支持检测以下目标类别：

```
person      - 人员
backpack    - 背包
laptop      - 笔记本电脑
book        - 书本
cup         - 水杯（可选）
seat_object - 占座物品（泛化类别）
```

## 实验流程

### 阶段1：基础测试（第1周）

- [ ] 准备1-3段自习室测试视频
- [ ] 使用YOLO26n预训练模型进行检测
- [ ] 记录检测效果和FPS性能
- [ ] 生成检测效果截图

### 阶段2：性能评估（第2周）

- [ ] 调整置信度阈值，优化检测结果
- [ ] 统计不同类别的检测准确率
- [ ] 分析检测失败案例

### 阶段3：数据标注与微调（第3-4周，可选）

- [ ] 采集100-200张自习室图片
- [ ] 标注 person/book/backpack/laptop 类别
- [ ] 微调YOLO26n模型
- [ ] 对比微调前后效果

## 输出文件

检测完成后，会生成以下输出：

```
outputs/
├── frames/          # 单帧检测结果图像
├── videos/          # 检测结果视频
└── logs/            # 检测日志
```

## 与其他模块的接口

任务包A的输出格式（供任务包B使用）：

```python
{
    'frame_id': 100,                          # 帧编号
    'timestamp': '2026-05-09 10:30:45',       # 时间戳
    'detections': [
        {
            'class': 'person',                # 类别
            'confidence': 0.92,               # 置信度
            'bbox': [100, 150, 250, 400],    # [x1, y1, x2, y2]
            'center': [175, 275]              # 中心点坐标
        },
        {
            'class': 'backpack',
            'confidence': 0.85,
            'bbox': [300, 200, 350, 280],
            'center': [325, 240]
        }
    ]
}
```

## 常见问题

**Q: 如何加速检测？**  
A: 在 `detect_video()` 中设置 `skip_frames=2` 或更高，跳帧处理会加快速度。

**Q: 检测框太多或太少？**  
A: 调整 `YOLODetector` 初始化时的 `conf_threshold` 参数。

**Q: 如何保存检测结果？**  
A: `detect_video()` 方法已支持，设置 `output_path` 参数即可。

## 参考资源

- YOLO26官方文档：https://docs.ultralytics.com/models/yolo26/
- OpenCV教程：https://docs.opencv.org/
- 项目完整文档：[project-introduction-and-task-allocation.md](../docs/project-introduction-and-task-allocation.md)

## 进度记录

| 阶段 | 任务 | 状态 | 完成日期 |
|-----|------|------|---------|
| 1   | 环境配置 | ⬜ | - |
| 1   | 数据收集 | ⬜ | - |
| 1   | 基础检测测试 | ⬜ | - |
| 2   | 性能评估 | ⬜ | - |
| 3   | 数据标注 | ⬜ | - |
| 3   | 模型微调 | ⬜ | - |

---

**最后更新**：2026-05-09  
**负责人**：任务包A (目标检测与数据处理)
