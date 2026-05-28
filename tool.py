import os
import sys
import subprocess
import shutil
import glob
from colorama import init, Fore, Style

# 初始化 colorama 支持终端颜色
init(autoreset=True)

# 获取脚本当前所在目录
if getattr(sys, 'frozen', False):
    # 如果是打包后的 exe
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    # 如果是普通的 .py 文件
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 自动配置临时工具路径环境
LOCAL_JDK = os.path.join(BASE_DIR, "jdk")
LOCAL_ADB = os.path.join(BASE_DIR, "platform-tools")
LOCAL_SCRCPY = os.path.join(BASE_DIR, "scrcpy")
LOCAL_BUILD_TOOLS = os.path.join(BASE_DIR, "build-tools")

# 智能组装系统环境变量
current_path = os.environ.get("PATH", "")
extra_paths = []
if os.path.exists(os.path.join(LOCAL_JDK, "bin")):
    extra_paths.append(os.path.join(LOCAL_JDK, "bin"))
if os.path.exists(LOCAL_ADB):
    extra_paths.append(LOCAL_ADB)
if os.path.exists(LOCAL_SCRCPY):
    extra_paths.append(LOCAL_SCRCPY)
if os.path.exists(LOCAL_BUILD_TOOLS):
    extra_paths.append(LOCAL_BUILD_TOOLS)

if extra_paths:
    os.environ["PATH"] = os.pathsep.join(extra_paths) + os.pathsep + current_path

def get_clean_path(prompt_text):
    """获取用户输入的路径，并自动剥离拖入文件时可能自带的双引号"""
    raw_path = input(prompt_text).strip()
    if (raw_path.startswith('"') and raw_path.endswith('"')) or (raw_path.startswith("'") and raw_path.endswith("'")):
        return raw_path[1:-1]
    return raw_path

def check_env():
    """检测本地环境组件状态"""
    print(Fore.CYAN + "当前环境状态：")
    
    if os.path.exists(os.path.join(LOCAL_JDK, "bin", "java.exe")):
        print(Fore.GREEN + " - JDK环境：正常")
    else:
        print(Fore.YELLOW + " - [警告] jdk 文件夹未找到")
        
    if os.path.exists(os.path.join(LOCAL_ADB, "adb.exe")):
        print(Fore.GREEN + " - ADB / Logcat环境：正常")
    else:
        print(Fore.YELLOW + " - [警告] platform-tools 文件夹未找到")
        
    if os.path.exists(os.path.join(LOCAL_SCRCPY, "scrcpy.exe")):
        print(Fore.GREEN + " - Scrcpy投屏环境：正常")
    else:
        print(Fore.YELLOW + " - [警告] scrcpy 文件夹未找到")

def find_tool_in_build_tools(tool_name):
    """自动获取当前脚本所在目录，并在该目录下的 build-tools 中寻找工具"""
    # 获取脚本当前所在的绝对路径 (例如 D:\AndroidAnti)
    
    if getattr(sys, 'frozen', False):
        # 如果是打包后的 exe
        base_dir = os.path.dirname(os.path.abspath(sys.executable))
    else:
        # 如果是普通的 .py 文件
        base_dir = os.path.dirname(os.path.abspath(__file__))

    # 动态拼接路径，不再写死盘符
    build_tools_path = os.path.join(base_dir, "build-tools")
    
    if not os.path.exists(build_tools_path):
        return None
    
    # 遍历 build-tools 下的每一个版本文件夹
    for version_dir in os.listdir(build_tools_path):
        full_dir = os.path.join(build_tools_path, version_dir)
        if os.path.isdir(full_dir):
            tool_path = os.path.join(full_dir, tool_name)
            if os.path.exists(tool_path):
                return tool_path
    return None

def find_apksigner():
    # 优先找 bat，没有的话尝试找 jar（如果你的环境是纯 Java 调用）
    path = find_tool_in_build_tools("apksigner.bat")
    return path if path else "apksigner"

def find_zipalign():
    path = find_tool_in_build_tools("zipalign.exe")
    return path if path else "zipalign"

def ensure_keystore():
    """保证本地有签名密钥库文件"""
    ks_path = os.path.join(BASE_DIR, "ks.keystore")
    if not os.path.exists(ks_path):
        print(Fore.BLUE + "正在生成本地临时签名密钥库...")
        cmd = [
            "keytool", "-genkeypair", "-v", 
            "-keystore", ks_path, 
            "-alias", "testkey", 
            "-keyalg", "RSA", 
            "-keysize", "2048", 
            "-validity", "10000", 
            "-storepass", "123456", 
            "-keypass", "123456", 
            "-dname", "CN=test"
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return ks_path

def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")

# ==================== 功能核心函数 ====================

def decode_apk():
    """二级菜单：选择 apktool 的高级功能"""
    clear_screen()
    print(Fore.BLUE + "【功能 1：解包 APK 高级设置】")
    print(" [1] 标准解包 (decode)")
    print(" [2] 解包且不解码资源 (只处理 manifest 和 smali，速度快)")
    print(" [3] 解包且不处理 smali (仅提取资源)")
    print(" [4] 强制覆盖输出目录 (force)")
    print(" [0] 返回上级菜单")
    
    sub_choice = input("\n请选择: ").strip()
    if sub_choice == "0":
        return

    apk = get_clean_path("请拖入APK文件并回车: ")
    if not apk or not os.path.exists(apk):
        print(Fore.RED + "文件不存在！")
        return
        
    out_dir = apk + "_out"
    # 构建命令列表
    cmd = ["apktool", "d", apk, "-o", out_dir]
    
    if sub_choice == "2":
        cmd.append("-r")
        print("模式：不解码资源")
    elif sub_choice == "3":
        cmd.append("-s")
        print("模式：不处理 smali")
    elif sub_choice == "4":
        cmd.append("-f")
        print("模式：强制覆盖")

    print("正在执行 apktool，请稍候...")
    subprocess.run(cmd, shell=True)
    print(Fore.GREEN + "操作成功完成。")

def pipeline_build():
    clear_screen()
    print(Fore.BLUE + "【功能 2：一键打包 + 4K对齐 + 自动签名 流水线】")
    folder = get_clean_path("请拖入源码文件夹并回车: ")
    if not folder or not os.path.exists(folder):
        print(Fore.RED + "路径无效或文件夹不存在！")
        return
    
    ks_path = ensure_keystore()
    temp_apk = folder + "_temp.apk"
    aligned_apk = folder + "_aligned.apk"
    final_apk = folder + "_pipeline_released.apk"
    
    print(Fore.CYAN + "\n>>> 步骤 1/3: 正在重新打包文件夹...")
    res = subprocess.run(["apktool", "b", folder, "-o", temp_apk], shell=True)
    if res.returncode != 0:
        print(Fore.RED + "打包失败，请检查编译日志。")
        return

    print(Fore.CYAN + "\n>>> 步骤 2/3: 正在进行 4K 对齐优化...")
    zipalign_tool = find_zipalign()
    res = subprocess.run([zipalign_tool, "-f", "4", temp_apk, aligned_apk], shell=True)
    if res.returncode != 0:
        print(Fore.RED + "4K 对齐失败。")
        if os.path.exists(temp_apk): os.remove(temp_apk)
        return

    print(Fore.CYAN + "\n>>> 步骤 3/3: 正在进行自动安全签名...")
    signer_tool = find_apksigner()
    
    # 优先尝试 apksigner
    res = subprocess.run([signer_tool, "sign", "--ks", ks_path, "--ks-pass", "pass:123456", "--out", final_apk, aligned_apk], shell=True)
    
    # 如果 apksigner 失败，降级尝试 jarsigner
    if res.returncode != 0:
        print(Fore.YELLOW + "高级签名失败，正在切换至 JDK 兼容签名模式...")
        shutil.copy(aligned_apk, final_apk)
        res = subprocess.run(["jarsigner", "-keystore", ks_path, "-storepass", "123456", "-keypass", "123456", final_apk, "testkey"], shell=True)

    # 清理中间临时文件
    if os.path.exists(temp_apk): os.remove(temp_apk)
    if os.path.exists(aligned_apk): os.remove(aligned_apk)
    
    if res.returncode == 0:
        print(Fore.GREEN + f"\n[成功] 流水线作业完成！最终成品包:\n{final_apk}")
    else:
        print(Fore.RED + "签名最终失败，请检查环境。")

def open_jadx():
    """二级菜单：按参数细分功能的 JADX 分析"""
    while True:
        clear_screen()
        print(Fore.BLUE + "【功能 3：JADX 高级分析设置】")
        print(" [1] 默认模式 (打开 GUI 界面)")
        print(" [2] 快速反编译 (导出 Java 代码到本地文件夹)")
        print(" [3] 详细模式 (显示所有隐藏代码 + 反混淆)")
        print(" [4] 多线程模式 (加速分析)")
        print(" [5] 深度逆向导出 (组合参数: 全面增强)")
        print(" [0] 返回上级菜单")
        
        choice = input("\n请选择: ").strip()
        if choice == "0": break
        
        apk = get_clean_path("请拖入 APK 文件: ")
        if not apk or not os.path.exists(apk):
            print(Fore.RED + "文件不存在！")
            continue
            
        jadx_jar = glob.glob(os.path.join(BASE_DIR, "jadx", "lib", "jadx-gui-*.jar"))[0]
        out_dir = apk + "_jadx_out"
        
        # 1. 打开 GUI
        if choice == "1":
            os.system(f'start javaw -jar "{jadx_jar}" "{apk}"')
            break
            
        # 2-5. 命令行导出模式
        else:
            cmd = ["java", "-jar", jadx_jar, "-d", out_dir]
            
            if choice == "3":
                cmd.extend(["--deobf", "--show-bad-code"])
                print(Fore.YELLOW + "模式：详细模式 (已开启反混淆与坏代码显示)")
            elif choice == "4":
                cmd.extend(["--threads-count", "4"])
                print(Fore.YELLOW + "模式：多线程模式 (已开启 4 线程加速)")
            elif choice == "5":
                # 深度逆向组合：反混淆 + 坏代码 + 全限定名 + 多线程
                cmd.extend(["--deobf", "--show-bad-code", "--no-imports", "--threads-count", "4"])
                print(Fore.MAGENTA + "模式：深度逆向导出 (已启用全面增强参数)")
            else:
                print("模式：快速反编译")
            
            cmd.append(apk)
            print("正在后台执行反编译，请稍候...")
            subprocess.run(cmd)
            input(Fore.GREEN + f"\n操作完成！代码已导出至: {out_dir}\n按回车键返回...")

def clear_framework():
    clear_screen()
    print(Fore.BLUE + "【功能 4：清除 框架缓存】")
    subprocess.run(["apktool", "empty-framework-dir"], shell=True)
    print(Fore.GREEN + "缓存已清除。")

def build_folder():
    clear_screen()
    print(Fore.BLUE + "【功能 5：单步：打包 文件夹】")
    folder = get_clean_path("请拖入文件夹并回车: ")
    if not folder or not os.path.exists(folder):
        print(Fore.RED + "路径无效！")
        return
    out_apk = folder + "_new.apk"
    print("正在打包，请稍候...")
    subprocess.run(["apktool", "b", folder, "-o", out_apk], shell=True)
    print(Fore.GREEN + "操作完成。")

def zipalign_apk():
    clear_screen()
    print(Fore.BLUE + "【功能 6：单步：4K 对齐 APK】")
    apk = get_clean_path("请拖入APK文件并回车: ")
    if not apk or not os.path.exists(apk):
        print(Fore.RED + "文件不存在！")
        return
    out_apk = apk + "_aligned.apk"
    zipalign_tool = find_zipalign()
    subprocess.run([zipalign_tool, "-v", "-f", "4", apk, out_apk], shell=True)
    print(Fore.GREEN + "操作完成。")

def sign_apk():
    clear_screen()
    print(Fore.BLUE + "【功能 7：单步：自动签名 APK】")
    apk = get_clean_path("请拖入APK文件并回车: ")
    if not apk or not os.path.exists(apk):
        print(Fore.RED + "文件不存在！")
        return
    ks_path = ensure_keystore()
    signer_tool = find_apksigner()
    subprocess.run([signer_tool, "sign", "--ks", ks_path, "--ks-pass", "pass:123456", apk], shell=True)
    print(Fore.GREEN + "操作完成。")

def adb_install():
    clear_screen()
    print(Fore.BLUE + "【功能 8：安装 APK 到手机】")
    subprocess.run(["adb", "devices"], shell=True)
    apk = get_clean_path("请拖入准备安装的 APK 文件并回车: ")
    if not apk or not os.path.exists(apk):
        print(Fore.RED + "文件不存在！")
        return
    subprocess.run(["adb", "install", "-r", apk], shell=True)

def adb_wireless():
    while True:
        clear_screen()
        print("=======================================================")
        print("                ADB WIRELESS DEBUGGING                 ")
        print("=======================================================")
        print(" [1] 首次配对设备 (adb pair)")
        print(" [2] 直接连接设备 (adb connect)")
        print(" [3] 断开所有无线连接 (adb disconnect)")
        print(" [0] 返回主菜单")
        print("=======================================================")
        choice = input("Choice: ").strip()
        if choice == "1":
            ip = input("Enter IP:Port: ").strip()
            code = input("Enter Pairing Code: ").strip()
            subprocess.run(["adb", "pair", ip, code], shell=True)
            input("\n按回车继续...")
        elif choice == "2":
            ip = input("Enter IP:Port: ").strip()
            subprocess.run(["adb", "connect", ip], shell=True)
            subprocess.run(["adb", "devices"], shell=True)
            input("\n按回车继续...")
        elif choice == "3":
            subprocess.run(["adb", "disconnect"], shell=True)
            input("\n按回车继续...")
        elif choice == "0":
            break

def adb_logcat():
    clear_screen()
    print("=======================================================")
    print("                 ADB LOGCAT TRACKING                   ")
    print("=======================================================")
    print(" [1] 抓取全部原始日志")
    print(" [2] 只抓取崩溃错误日志")
    print(" [0] 返回主菜单")
    print("=======================================================")
    choice = input("Choice: ").strip()
    
    # 构造开启新窗口的命令
    # start "窗口标题" 是 Windows 原生功能，确保窗口独立存在
    if choice == "1":
        os.system('start "Logcat 全部日志" cmd /k "adb logcat -v time"')
    elif choice == "2":
        os.system('start "Logcat 崩溃日志" cmd /k "adb logcat *:E AndroidRuntime:V"')
    else:
        return

def run_scrcpy():
    clear_screen()
    print("=======================================================")
    print("                 SCRCPY SCREEN MIRRORING               ")
    print("=======================================================")
    print(" [1] 标准投屏模式")
    print(" [2] 流畅投屏模式 (无线推荐)")
    print(" [3] 只读投屏模式")
    print(" [0] 返回主菜单")
    print("=======================================================")
    choice = input("Choice: ").strip()
    
    # 获取 scrcpy 的绝对路径，确保 start 命令能找到它
    scrcpy_exe = os.path.join(LOCAL_SCRCPY, "scrcpy.exe")
    
    # 构造命令：使用 start 命令启动新窗口，/B 参数可选但建议直接用 start
    # 将参数放入引号中，通过 cmd /c 执行，确保完整环境加载
    if choice == "1":
        os.system(f'start "Scrcpy 投屏" "{scrcpy_exe}"')
    elif choice == "2":
        os.system(f'start "Scrcpy 投屏" "{scrcpy_exe}" --max-size 1024 --video-bit-rate 4M --max-fps 30')
    elif choice == "3":
        os.system(f'start "Scrcpy 投屏" "{scrcpy_exe}" --read-only')

# ==================== 主菜单循环 ====================

def main():
    while True:
        clear_screen()
        print(Fore.CYAN + "=======================================================")
        print(Fore.CYAN + "                 Android 逆向综合助手 v1.0              ")
        print(Fore.CYAN + "=======================================================")
        print("  [1] 解包 APK (Decode / d)")
        print("  [2] 一键打包 + 4K对齐 + 自动签名 (流水线 / build_all)")
        print("  [3] 使用 JADX 打开 APK (静态分析查看源码)")
        print("  [4] 清除 框架缓存 (Clear Framework)")
        print(Fore.CYAN + " -------------------------------------------------------")
        print("  [5] 单步：打包 文件夹 (Build / b)")
        print("  [6] 单步：4K 对齐 APK (ZipAlign)")
        print("  [7] 单步：自动签名 APK (apksigner / jarsigner)")
        print(Fore.CYAN + " -------------------------------------------------------")
        print("  [8] 安装 APK 到手机 (使用 platform-tools / adb)")
        print("  [9] ADB 远程无线连接 (WiFi 调试配对)")
        print("  [10] 开启独立窗口 Logcat 日志抓取 (查看运行报错)")
        print("  [11] 手机实时投屏控制 (scrcpy 镜像操控)")
        print("  [0] 退出脚本")
        print(Fore.CYAN + "=======================================================")
        check_env()
        print(Fore.CYAN + "=======================================================")
        
        choice = input("请输入选项数字并回车: ").strip()
        
        if choice == "1": decode_apk()
        elif choice == "2": pipeline_build()
        elif choice == "3": open_jadx()
        elif choice == "4": clear_framework()
        elif choice == "5": build_folder()
        elif choice == "6": zipalign_apk()
        elif choice == "7": sign_apk()
        elif choice == "8": adb_install()
        elif choice == "9": adb_wireless()
        elif choice == "10": adb_logcat()
        elif choice == "11": run_scrcpy()
        elif choice == "0": sys.exit(0)
        else: continue
        
        input(Fore.BLUE + "\n操作完成，按回车键返回主菜单...")

if __name__ == "__main__":
    main()