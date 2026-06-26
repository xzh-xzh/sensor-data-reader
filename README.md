# 传感器数据读取

这是从原上位机中抽取出来的独立串口读取应用，界面按串口助手方式组织，支持：

- 实时连接串口并读取数据
- 文本/HEX 接收显示、时间戳、自动滚动
- 发送文本或 HEX 数据
- 快捷发送 `ML SCAN`、`ML START`、`ML STOP`、`ML CALIB`、`ML FLAG`
- 自动解析 `sensorN: x, y, z` 格式的传感器数据
- 实时显示传感器最新值和 X/Y/Z 曲线
- 保存接收区文本、保存解析后的 CSV、启动/停止自动记录

## 运行

```bat
cd /d D:\codex\传感器数据读取
install_dependencies.bat
run.bat
```

也可以手动运行：

```bat
"D:\xzh\anaconda3\envs\gui\python.exe" -m pip install -r requirements.txt
"D:\xzh\anaconda3\envs\gui\python.exe" main.py
```

## 打包

```bat
cd /d D:\codex\传感器数据读取
build_exe.bat
```

生成文件夹：

```text
D:\codex\传感器数据读取\dist\传感器数据读取
```

运行文件：

```text
D:\codex\传感器数据读取\dist\传感器数据读取\传感器数据读取.exe
```

打包脚本会注入 `pyinstaller_hooks\pyqt6_dll_path.py`，用于确保 PyQt6 的 Qt DLL 在 exe 启动时可被 Windows 加载。spec 文件还会排除 Anaconda base 里的 `icuuc.dll` 和 `icudt73.dll`，避免覆盖 PyQt6 依赖的 Windows ICU。

## 数据格式

解析器兼容原工程的传感器数据格式：

```text
sensor0: 1.23, -4.56, 7.89
```

其中 `sensor0` 中的数字为传感器编号，后面三个数值分别显示为 X/Y/Z。

## 保存位置

默认保存目录为本应用目录下的 `data` 文件夹。自动记录会同时生成：

- `raw_YYYYMMDD_HHMMSS.txt`：原始接收日志
- `parsed_YYYYMMDD_HHMMSS.csv`：解析后的传感器数据
