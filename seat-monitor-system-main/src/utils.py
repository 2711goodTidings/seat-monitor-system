# 通用工具函数

import cv2
import json
from pathlib import Path


def load_seats_config(config_path):
    """
    加载座位区域配置文件
    
    Args:
        config_path: 配置文件路径 (JSON格式)
        
    Returns:
        seats_config: 座位配置字典
    """
    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_seats_config(config, output_path):
    """
    保存座位区域配置文件
    
    Args:
        config: 座位配置字典
        output_path: 输出文件路径
    """
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def point_in_polygon(point, polygon):
    """
    判断点是否在多边形内（使用射线算法）
    
    Args:
        point: (x, y) 坐标
        polygon: [(x1, y1), (x2, y2), ...] 多边形顶点
        
    Returns:
        bool: 点是否在多边形内
    """
    x, y = point
    n = len(polygon)
    inside = False
    
    p1x, p1y = polygon[0]
    for i in range(1, n + 1):
        p2x, p2y = polygon[i % n]
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xinters:
                        inside = not inside
        p1x, p1y = p2x, p2y
    
    return inside


def find_seat_by_point(point, seats_config):
    """
    根据点坐标查找所属座位
    
    Args:
        point: (x, y) 坐标
        seats_config: 座位配置字典
        
    Returns:
        seat_id: 座位编号，如果没找到则返回None
    """
    for seat_id, seat_info in seats_config.items():
        polygon = seat_info['points']
        if point_in_polygon(point, polygon):
            return seat_id
    
    return None


def draw_polygon(image, polygon, color=(0, 255, 0), thickness=2, text=""):
    """
    在图像上绘制多边形
    
    Args:
        image: 输入图像
        polygon: [(x1, y1), (x2, y2), ...] 多边形顶点
        color: RGB颜色
        thickness: 线宽
        text: 标签文本
        
    Returns:
        image: 绘制后的图像
    """
    import numpy as np
    
    points = np.array(polygon, np.int32)
    cv2.polylines(image, [points], True, color, thickness)
    
    if text:
        cx = int(np.mean([p[0] for p in polygon]))
        cy = int(np.mean([p[1] for p in polygon]))
        cv2.putText(image, text, (cx, cy), cv2.FONT_HERSHEY_SIMPLEX, 
                    0.5, color, 2)
    
    return image


def draw_bbox(image, bbox, label="", confidence=0.0, color=(0, 255, 0)):
    """
    在图像上绘制检测框
    
    Args:
        image: 输入图像
        bbox: [x1, y1, x2, y2] 边界框
        label: 标签文本
        confidence: 置信度
        color: RGB颜色
        
    Returns:
        image: 绘制后的图像
    """
    x1, y1, x2, y2 = [int(v) for v in bbox]
    cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)
    
    if label:
        text = f"{label} {confidence:.2f}" if confidence > 0 else label
        cv2.putText(image, text, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, color, 2)
    
    return image
