# 给 C 的对接说明

## 1. C 需要读取什么

C 不需要重新运行 YOLO，也不需要读取原始视频。

C 只需要读取 B 模块生成的统一接口文件：

```text
outputs/b_status/seat_runtime_status.json
```

完整路径：

```text
D:\visual\seat-monitor-system-main\seat-monitor-system-main\outputs\b_status\seat_runtime_status.json
```

这个文件已经由 B 模块根据 A 的座位检测结果和临时离开状态机生成。

## 2. B 是怎么读取 A 的输出的

A 模块输出的核心文件是：

```text
D:\visual\seat-monitor-system-main\seat-monitor-system-main\outputs\seat_status\demo_seat_status.json
```

B 主要读取其中两个部分：

```text
summary：每个座位的最终统计状态
frames：每一帧中每个座位的状态
```

B 脚本位置：

```text
src/read_b_input.py
```

代码中使用脚本位置自动定位项目根目录：

```python
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT_JSON = PROJECT_ROOT / "outputs" / "seat_status" / "demo_seat_status.json"
DEFAULT_OUTPUT_JSON = PROJECT_ROOT / "outputs" / "b_status" / "seat_runtime_status.json"
```

这样可以避免因为终端目录不同导致相对路径找不到文件。

## 3. B 使用的 Python 环境

B 使用的 Python 环境是：

```text
D:\cache\anaconda\envs\seat-monitor-b\python.exe
```

运行 B 模块：

```powershell
cd D:\visual\seat-monitor-system-main\seat-monitor-system-main
& D:\cache\anaconda\envs\seat-monitor-b\python.exe src\read_b_input.py
```

如果需要指定 demo 临时离开阈值为 3 秒：

```powershell
& D:\cache\anaconda\envs\seat-monitor-b\python.exe src\read_b_input.py --away-threshold-seconds 3
```

如果需要生成 5 秒阈值版本：

```powershell
& D:\cache\anaconda\envs\seat-monitor-b\python.exe src\read_b_input.py --away-threshold-seconds 5 --output outputs\b_status\seat_runtime_status_5s.json
```

正式给 C 对接时，建议只读取主文件：

```text
outputs/b_status/seat_runtime_status.json
```

## 4. B 已经完成了什么

B 已完成：

```text
1. 成功读取 A 的 demo_seat_status.json。
2. 从 summary 读取每个座位的最终状态。
3. 从 frames 逐帧读取每个座位的状态变化。
4. 实现 temporarily_away 临时离开状态。
5. 实现 demo 阈值后转为 object_only 疑似物品占座。
6. 支持命令行配置阈值，例如 3 秒或 5 秒。
7. 输出 C 可直接读取的 seat_runtime_status.json。
```

## 5. B 的状态机规则

B 在 A 的基础状态上增加业务状态机。

A 原始状态：

```text
empty：空座
occupied：有人使用
object_only：无人但有物品
```

B 输出给 C 的业务状态：

```text
empty：空座，可以预约
occupied：有人使用，不可预约
temporarily_away：临时离开，不可预约
object_only：疑似物品占座，不可预约，可进入管理员复核
suspected_long_absence：疑似长期占座，不可预约，管理员处理
```

状态机规则：

```text
如果座位有人：
    status = occupied
    can_reserve = false
    清空离开计时

如果座位无人且没有物品：
    status = empty
    can_reserve = true
    清空离开计时

如果座位无人但有物品：
    先进入 temporarily_away
    can_reserve = false
    开始累计 away_seconds

如果 temporarily_away 超过 demo 阈值：
    status = object_only
    can_reserve = false

如果真实系统中长时间无人但有物品：
    status = suspected_long_absence
    can_reserve = false
```

当前 demo 阈值可设置为：

```text
3 秒或 5 秒
```

真实系统建议设置为：

```text
15-30 分钟
```

## 6. 当前 demo 结果

当前 B 输出结果：

```text
A01 empty 空座，可预约
A02 object_only 疑似物品占座，不可预约
A03 empty 空座，可预约
A04 empty 空座，可预约
A05 empty 空座，可预约
```

A02 的含义：

```text
A02 前面有人使用，后面人离开，但桌面仍检测到 bottle/book/cup/laptop/seat_object 等物品。
无人但有物品的状态超过 demo 阈值后，B 将其判定为 object_only 疑似物品占座。
```

## 7. C 应该怎么读取 JSON

C 主要读取：

```text
seats
```

示例结构：

```json
{
  "timestamp": "2026-05-25 18:30:00",
  "mode": "demo",
  "seats": {
    "A01": {
      "status": "empty",
      "status_cn": "空座",
      "has_person": false,
      "has_object": false,
      "can_reserve": true,
      "away_seconds": 0,
      "detected_objects": {}
    },
    "A02": {
      "status": "object_only",
      "status_cn": "疑似物品占座",
      "has_person": false,
      "has_object": true,
      "can_reserve": false,
      "away_seconds": 6.27,
      "detected_objects": {
        "seat_object": 527,
        "bottle": 398,
        "book": 34
      }
    }
  }
}
```

C 做预约判断时，建议优先读取：

```text
seats.<seat_id>.can_reserve
```

也可以读取：

```text
seats.<seat_id>.status == "empty"
```

推荐逻辑：

```text
can_reserve = true：可以预约
can_reserve = false：不可预约
```

## 8. C 需要关注的字段

```text
status：英文状态，用于程序逻辑
status_cn：中文状态，用于界面展示
has_person：当前最终状态是否有人
has_object：当前最终状态是否有物品
can_reserve：是否可以预约
away_seconds：无人但有物品持续时间
detected_objects：检测到的物品统计
```

## 9. 给 C 的最小读取示例

```python
import json
from pathlib import Path

json_path = Path("outputs/b_status/seat_runtime_status.json")

with json_path.open("r", encoding="utf-8") as f:
    data = json.load(f)

for seat_id, seat in data["seats"].items():
    print(
        seat_id,
        seat["status"],
        seat["status_cn"],
        "can_reserve=",
        seat["can_reserve"],
    )
```

## 10. 注意事项

```text
1. C 不要读取旧视频或旧中间结果。
2. C 不需要再判断 YOLO 检测框。
3. C 不需要自己计算临时离开时间。
4. C 只需要读取 B 的 seat_runtime_status.json。
5. 如果 status 是 object_only 或 suspected_long_absence，可以在界面上提示管理员复核。
```

