# 给 B 的对接说明

## 1. 这份文件夹是什么

这是 A 模块当前最新输出，供 B 模块继续做“目标追踪、座位状态判断、临时离开/疑似占座规则”对接。

注意：不要使用旧的中间结果视频。之前有一版把 A03 判成“疑似物品占座”，那是旧 ROI/旧规则导致的错误结果。现在以本文件夹里的最新结果为准。

## 2. 当前 demo 结论

当前只监测前排 5 个座位：

```text
A01 空座
A02 疑似物品占座
A03 空座
A04 空座
A05 空座
```

视频剧情是：A02 先有人使用，后面人离开并拿走水瓶，但课本留在桌面上，所以最终 A02 判定为疑似物品占座。

## 3. 为什么视频里不一定看到 book 框

YOLO26n 预训练模型对水瓶这类立体物体比较稳定，对平放在桌面上的课本仍可能不够稳定。检测日志里可能出现少量 `book` 检测，但不适合作为最终占座判断的唯一依据。

因此 A 模块采用：

```text
YOLO26n 目标检测 + 固定机位 ROI 静态留存物检测
```

其中：

```text
person / bottle / cup / laptop / 少量 book 来自 YOLO26n
seat_object 来自固定机位桌面区域差分，用来补充识别课本这类扁平遗留物
```

所以最终用于判断“课本留下占座”的主要字段是：

```text
detected_objects 里的 seat_object
final_status = object_only
```

## 4. B 最需要读取的文件

最重要：

```text
outputs_seat_status_demo_seat_status.json
```

用于人工查看统计：

```text
outputs_seat_status_demo_seat_summary.csv
```

座位 ROI 配置：

```text
data_seats.json
```

演示视频：

```text
outputs_seat_status_demo_seat_status.mp4
outputs_videos_demo_detected.mp4
```

原视频也已提供：

```text
data_videos_demo.mp4
```

## 5. JSON 怎么读

读取 `outputs_seat_status_demo_seat_status.json`。

如果只做预约/状态判断，读：

```text
summary
```

每个座位字段含义：

```text
final_status：最终状态，按视频末尾稳定状态判断
final_status_cn：中文状态
person_frames：整段视频中检测到人的帧数
object_frames：无人但有物品的帧数，也就是疑似占座帧数
object_presence_frames：检测到物品的帧数，不管有没有人
detected_objects：检测到的物品类别和次数
tail_status_counts：视频末尾窗口内的状态统计
empty_frames：空座帧数
```

`final_status` 当前使用三种值：

```text
empty：空座，可以预约
occupied：有人使用，不可以预约
object_only：疑似物品占座，可进入倒计时或管理员复核
```

当前 A02 的核心结果：

```text
final_status = object_only
final_status_cn = 疑似物品占座
person_frames = 380
object_frames = 147
detected_objects 包含 seat_object、bottle、book 等
```

解释：A02 曾经有人使用，后面无人但桌面仍有静态遗留物，所以最终判定为疑似物品占座。

如果要做逐帧状态变化，读：

```text
frames
```

里面每一帧都有 A01-A05 的状态。

## 6. B 的环境配置

建议直接在完整项目根目录运行，不要只拿 `handoff_to_B` 单独运行。

完整项目路径：

```powershell
D:\visual\seat-monitor-system
```

进入项目：

```powershell
cd D:\visual\seat-monitor-system
```

使用项目内置 Python：

```powershell
.\.conda\python.exe --version
```

如果缺依赖：

```powershell
.\.conda\python.exe -m pip install -r requirements.txt
```

重新生成 A 模块结果：

```powershell
.\run_seat_status_demo.ps1
```

## 7. B 接下来要做什么

B 的主要任务不是重新做 YOLO 检测，而是在 A 的检测结果基础上继续完善状态逻辑。

建议 B 做：

```text
1. 读取 outputs/seat_status/demo_seat_status.json。
2. 根据 summary 或 frames 维护每个座位状态。
3. 增加临时离开/疑似长期占座规则。
4. 如果座位无人但有物品，先进入 temporarily_away。
5. 超过演示阈值后转为 object_only 或 suspected_long_absence。
6. 输出统一接口给 C 的可视化/预约模块。
```

演示阈值建议：

```text
demo 模式：无人但有物品持续 3-5 秒，判为疑似占座
真实系统：无人但有物品持续 15-30 分钟，判为疑似长期占座
```

建议 B 输出给 C 的接口格式：

```json
{
  "timestamp": "2026-05-15 12:30:00",
  "seats": {
    "A01": {
      "status": "empty",
      "has_person": false,
      "has_object": false,
      "detected_objects": {},
      "can_reserve": true
    },
    "A02": {
      "status": "object_only",
      "has_person": false,
      "has_object": true,
      "detected_objects": {
        "seat_object": 527,
        "book": 34
      },
      "can_reserve": false
    }
  }
}
```

## 8. 当前 A 已完成什么

```text
1. 新视频 demo.mp4 已处理。
2. 前排 5 个座位 ROI 已配置。
3. YOLO26n 检测已完成。
4. 人、水瓶、少量课本检测结果已输出。
5. 课本这类扁平遗留物已通过固定机位静态留存检测补充为 seat_object。
6. 座位状态 JSON、CSV、状态视频已生成。
7. 最终结果已按视频末尾状态判断：A02 为疑似物品占座。
```

## 9. 当前还没完整做的内容

```text
1. 当前版本的状态连续判断由 YOLO26n 检测结果、固定机位 ROI 和状态机规则共同完成，后续可加入目标追踪模块增强稳定性。
2. 临时离开/长期占座的计时状态机还需要 B 完善。
3. 预约、取消预约、超时释放需要 C 或 B/C 联合完成。
4. Streamlit 可视化界面需要 C 接入当前 JSON。
```
