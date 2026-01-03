#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import cv2
import os
import argparse
import sys
import time
from pathlib import Path

def get_safe_filename(filepath):
    """
    确保文件不覆盖：如果文件已存在，在文件名后追加 (1), (2) 等。
    """
    if not os.path.exists(filepath):
        return filepath
    
    path = Path(filepath)
    directory = path.parent
    stem = path.stem
    suffix = path.suffix
    
    counter = 1
    while True:
        new_filename = f"{stem}_{counter}{suffix}"
        new_filepath = directory / new_filename
        if not new_filepath.exists():
            return str(new_filepath)
        counter += 1

def format_time(seconds):
    """格式化秒数为 HH:MM:SS"""
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d}"

def extract_frames(video_path, output_dir, interval, mode='time', quality=95):
    """
    从视频中提取帧
    
    Args:
        video_path: 视频文件路径
        output_dir: 输出目录
        interval: 截图间隔（秒或帧数）
        mode: 'time' 或 'frame'
        quality: JPEG 质量 (1-100)
    """
    
    # 1. 检查输入文件
    if not os.path.exists(video_path):
        print(f"错误: 输入视频文件不存在: {video_path}")
        return False

    # 2. 创建输出目录
    try:
        os.makedirs(output_dir, exist_ok=True)
    except OSError as e:
        print(f"错误: 无法创建输出目录 {output_dir}: {e}")
        return False

    # 3. 打开视频
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"错误: 无法打开视频文件: {video_path}")
        return False

    # 获取视频属性
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    if fps <= 0:
        print("警告: 无法获取有效的 FPS，假设为 30.0")
        fps = 30.0
    
    duration = total_frames / fps if fps > 0 else 0
    
    print(f"\n--- 视频信息 ---")
    print(f"文件: {os.path.basename(video_path)}")
    print(f"FPS: {fps:.2f}")
    print(f"总帧数: {total_frames}")
    print(f"时长: {format_time(duration)} ({duration:.2f}秒)")
    print(f"----------------\n")

    # 准备处理变量
    video_filename = os.path.splitext(os.path.basename(video_path))[0]
    frame_count = 0
    saved_count = 0
    start_time = time.time()
    
    # 计算间隔（如果是时间模式，转换为帧间隔或时间阈值）
    # 为了准确性，我们使用时间戳比较
    next_capture_time = 0.0
    next_capture_frame = 0
    
    if mode == 'time':
        print(f"开始处理: 每 {interval} 秒截图一次...")
    else:
        print(f"开始处理: 每 {int(interval)} 帧截图一次...")
        next_capture_frame = interval # 第一帧通常是0，是否要截取第0帧？
        # 如果从第0帧开始截取，这里可以是0，然后每次加interval
        # 按照惯例，通常希望捕获 0, N, 2N...
        next_capture_frame = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            should_save = False
            current_time_pos = frame_count / fps
            
            if mode == 'time':
                # 时间模式：检查当前时间是否达到或超过下一次捕获时间
                # 注意：由于帧是离散的，我们找最接近的时间点
                # 简单逻辑：如果当前帧的时间 >= next_capture_time，则保存，并更新 next_capture_time
                if current_time_pos >= next_capture_time:
                    should_save = True
                    # 更新下一次捕获时间，避免连续帧重复捕获
                    # 确保下一次捕获时间严格大于当前
                    while next_capture_time <= current_time_pos:
                         next_capture_time += interval
            else:
                # 帧数模式
                if frame_count == next_capture_frame:
                    should_save = True
                    next_capture_frame += int(interval)

            if should_save:
                # 构建输出文件名
                if mode == 'time':
                    # 使用时间戳命名
                    suffix = f"{current_time_pos:.2f}s"
                else:
                    # 使用帧号命名
                    suffix = f"frame_{frame_count}"
                
                out_name = f"{video_filename}_{suffix}.jpg"
                out_path = os.path.join(output_dir, out_name)
                
                # 检查文件是否存在，防止覆盖
                out_path = get_safe_filename(out_path)
                
                # 保存图片
                cv2.imwrite(out_path, frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
                saved_count += 1
                
                # 简单的行内进度更新，避免刷屏
                sys.stdout.write(f"\r已保存: {saved_count} 张 | 进度: {frame_count}/{total_frames} ({frame_count/total_frames*100:.1f}%)")
                sys.stdout.flush()

            frame_count += 1

    except KeyboardInterrupt:
        print("\n\n用户中断处理。")
    except Exception as e:
        print(f"\n\n处理过程中发生错误: {e}")
    finally:
        cap.release()
        end_time = time.time()
        print(f"\n\n--- 处理完成 ---")
        print(f"总耗时: {end_time - start_time:.2f} 秒")
        print(f"共保存截图: {saved_count} 张")
        print(f"输出目录: {output_dir}")

def main():
    parser = argparse.ArgumentParser(description="视频周期性截图工具 (OpenCV)")
    
    parser.add_argument('-i', '--input', required=True, help="输入视频文件路径")
    parser.add_argument('-o', '--output', required=True, help="输出目录路径")
    parser.add_argument('-n', '--interval', type=float, required=True, help="截图间隔 (秒数 或 帧数)")
    parser.add_argument('-m', '--mode', choices=['time', 'frame'], default='time', help="截图模式: time(按秒) 或 frame(按帧数). 默认: time")
    parser.add_argument('-q', '--quality', type=int, default=95, help="截图质量 (1-100). 默认: 95")
    
    args = parser.parse_args()
    
    # 参数验证
    if args.interval <= 0:
        print("错误: 间隔必须大于 0")
        sys.exit(1)
        
    if args.quality < 1 or args.quality > 100:
        print("错误: 质量必须在 1-100 之间")
        sys.exit(1)
        
    # 如果是 frame 模式，interval 应该是整数
    if args.mode == 'frame' and not args.interval.is_integer():
        print("警告: 帧数模式下，间隔将被转换为整数")
    
    extract_frames(
        video_path=args.input,
        output_dir=args.output,
        interval=args.interval,
        mode=args.mode,
        quality=args.quality
    )

if __name__ == "__main__":
    main()
