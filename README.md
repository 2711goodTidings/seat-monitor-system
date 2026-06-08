# Seat Monitor System

基于 YOLO26n 和固定机位 ROI 的高校自习室座位状态监测 demo。

当前 demo 监测前排 5 个座位：A01-A05。最终状态结果：

```text
A01 空座
A02 疑似物品占座
A03 空座
A04 空座
A05 空座
```

说明：A02 先有人使用，后续人离开并拿走水瓶，但课本留在桌面上。由于通用 YOLO 检测模型对平放课本这类扁平物体仍可能不够稳定，项目在 YOLO26n 检测之外补充了固定机位 ROI 静态留存物检测，将课本类遗留物归为 `seat_object`。

## 目录说明

```text
src/detect.py                    YOLO26n 检测脚本
src/seat_status.py               座位 ROI 映射、状态判断、状态视频生成
data/videos/demo.mp4             当前演示视频
data/seats.json                  A01-A05 座位 ROI 配置
outputs/logs/demo_detections.json        YOLO 检测日志
outputs/seat_status/demo_seat_status.json 核心状态结果
outputs/seat_status/demo_seat_summary.csv 状态统计表
outputs/seat_status/demo_seat_status.mp4  状态叠加演示视频
handoff_to_B/                    给 B 同学的对接材料
```

## 环境配置

推荐 Python 3.10。B 同学如果只做状态机，可以不重新跑 YOLO。

```powershell
conda create -n seat-monitor-b python=3.10 -y
conda activate seat-monitor-b
python -m pip install opencv-python numpy
```

如果要完整安装依赖：

```powershell
python -m pip install -r requirements.txt
```

## 运行

如果只重新生成座位状态结果：

```powershell
python src\seat_status.py --detections outputs\logs\demo_detections.json --video data\videos\demo.mp4 --seats data\seats.json --output-dir outputs\seat_status --sample-count 8
```

如果要重新跑 YOLO 检测：

```powershell
python src\detect.py --source data\videos\demo.mp4 --model models\yolo26n.pt --conf 0.25 --skip-frames 2 --output-dir outputs --device cpu
```

Windows PowerShell 一键运行：

```powershell
.\run_seat_status_demo.ps1
```

## 给 B 的对接

B 主要读取：

```text
outputs/seat_status/demo_seat_status.json
```

如果只做预约/状态判断，读取 `summary`：

```text
empty：空座，可以预约
occupied：有人使用，不可预约
object_only：疑似物品占座，可进入倒计时或管理员复核
```

更详细说明见：

```text
handoff_to_B/README_FOR_B.md
```
