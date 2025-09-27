import sys
from pathlib import Path
import subprocess
from tqdm import tqdm

def process_videos_with_subs(folder_path):
    """
    检查指定文件夹下所有视频文件及其同名字幕文件（支持额外后缀），
    并运行 alass 命令，并显示进度。

    :param folder_path: 待检查的文件夹路径（字符串）。
    """
    folder = Path(folder_path)

    if not folder.is_dir():
        print(f"错误: 文件夹不存在或不是目录: {folder_path}")
        return

    # 定义支持的视频和字幕文件扩展名
    VIDEO_EXTS = {'.mkv', '.mp4'}
    SUB_EXTS = {'.srt', '.ass', '.vtt'}

    # --- 第一步：预先收集所有需要处理的文件对 ---
    files_to_process = []
    
    # 使用 glob 来更灵活地匹配文件
    video_files = []
    for ext in VIDEO_EXTS:
        # 收集所有支持的视频文件
        video_files.extend(folder.glob(f"*{ext}"))

    for video_file in video_files:
        # 视频文件的主文件名（不含视频后缀）
        stem = video_file.stem 
        
        matched_sub_file = None
        
        # 遍历所有支持的字幕后缀
        for sub_ext in SUB_EXTS:
            # 使用 glob 模式来匹配：主文件名 + 任意内容 + 字幕后缀
            # 例如：[VCB-Studio] Tamako Market [03]*.mkv 匹配 
            #       [VCB-Studio] Tamako Market [03]*.sc.ass
            
            # 我们只需要匹配和视频文件stem开头相同的文件，然后判断其后缀
            # 由于视频文件可能已经有复杂的名称，我们尝试两种匹配方式：
            
            # 1. 严格同名匹配（兼容没有额外后缀的情况）
            potential_sub = folder / (stem + sub_ext)
            if potential_sub.is_file():
                matched_sub_file = potential_sub
                break
            
            # 2. 宽松匹配（匹配带有 .sc, .zh 等额外后缀的情况）
            # 匹配模式为：<视频主文件名>.*<字幕后缀>
            # 例如：[...].mkv 的 stem 是 '[...]', 匹配 '[...]*.ass'
            
            # 注意: Path.glob 默认只会搜索文件夹下的第一级文件
            # 使用 f-string 的 glob 模式：
            for potential_sub_with_extra in folder.glob(f"{stem}.*{sub_ext}"):
                # 找到即停止
                matched_sub_file = potential_sub_with_extra
                break
            
            if matched_sub_file:
                break # 找到字幕文件后，跳出字幕后缀循环

        if matched_sub_file:
            # 确保找到的字幕文件和视频文件不是同一个（虽然可能性很小）
            if matched_sub_file != video_file:
                files_to_process.append((video_file, matched_sub_file))

    # --- 第二步：显示进度条并执行命令 ---
    total_count = len(files_to_process)
    if total_count == 0:
        print(f"在 {folder_path} 中未找到任何匹配的视频和字幕文件。")
        return

    print(f"--- 发现 {total_count} 组文件，开始处理... ---")

    # 使用 tqdm 包装可迭代对象，自动生成进度条
    with tqdm(total=total_count, desc="处理进度", unit="文件对") as pbar:
        for video_file, sub_file in files_to_process:
            command = [
                'alass-cli',
                str(video_file), 
                str(sub_file), 
                str(sub_file) # 输出覆盖原字幕文件
            ]
            
            # 更新进度条右侧的显示信息
            pbar.set_postfix_str(f"当前: {video_file.name}")
            
            try:
                # 运行命令，抑制 alass 自身的输出以保持简洁
                subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                pbar.update(1)
            except subprocess.CalledProcessError:
                # 仅在出错时打印警告
                print(f"\n[警告] {video_file.name} 处理失败。")
                pbar.update(1) # 失败也要推进进度条
            except FileNotFoundError:
                print("\n[错误] 'alass-cli' 命令未找到，请请运行命令 cargo install alass-cli 以安装alass。")
                return

    print("--- 所有文件处理完毕。---")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python script_name.py <文件夹路径>")
        sys.exit(1)
        
    target_folder_path = sys.argv[1]
    process_videos_with_subs(target_folder_path)